package com.minutebook.service;

import com.minutebook.config.AiServiceConfig;
import com.minutebook.dto.AiServiceIndexRequestDto;
import com.minutebook.model.*;
import com.minutebook.model.enums.MeetingStatus;
import com.minutebook.model.enums.Priority;
import com.minutebook.repository.*;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

/**
 * Async orchestrator for the full meeting processing pipeline.
 * Coordinates: file storage → transcription → summarization → semantic indexing → persistence.
 */
@Service
public class MeetingProcessingService {

    private static final Logger log = LoggerFactory.getLogger(MeetingProcessingService.class);

    private final MeetingRepository meetingRepository;
    private final TranscriptSegmentRepository segmentRepository;
    private final KeyDecisionRepository decisionRepository;
    private final ActionItemRepository actionItemRepository;
    private final ChapterRepository chapterRepository;
    private final TranscriptionService transcriptionService;
    private final SummarizationService summarizationService;
    private final AiServiceClient aiServiceClient;
    private final AiServiceConfig aiServiceConfig;

    public MeetingProcessingService(
            MeetingRepository meetingRepository,
            TranscriptSegmentRepository segmentRepository,
            KeyDecisionRepository decisionRepository,
            ActionItemRepository actionItemRepository,
            ChapterRepository chapterRepository,
            TranscriptionService transcriptionService,
            SummarizationService summarizationService,
            AiServiceClient aiServiceClient,
            AiServiceConfig aiServiceConfig) {
        this.meetingRepository = meetingRepository;
        this.segmentRepository = segmentRepository;
        this.decisionRepository = decisionRepository;
        this.actionItemRepository = actionItemRepository;
        this.chapterRepository = chapterRepository;
        this.transcriptionService = transcriptionService;
        this.summarizationService = summarizationService;
        this.aiServiceClient = aiServiceClient;
        this.aiServiceConfig = aiServiceConfig;
    }

    /**
     * Process a meeting asynchronously — transcription, summarization, and vector indexing.
     * Updates status at each stage so the frontend can poll for progress.
     */
    @Async("meetingProcessingExecutor")
    public void processAsync(String meetingId) {
        log.info("Starting async processing for meeting: {}", meetingId);

        try {
            Meeting meeting = meetingRepository.findById(meetingId)
                    .orElseThrow(() -> new RuntimeException("Meeting not found: " + meetingId));

            Path audioPath = Paths.get(meeting.getAudioPath());

            // ── Step 1: Transcription ─────────────────────────────────
            List<TranscriptSegment> savedSegments =
                    segmentRepository.findByMeetingIdOrderBySequenceAsc(meetingId);

            if (savedSegments != null && !savedSegments.isEmpty()) {
                log.info("Meeting {} already has {} saved transcript segments; skipping audio transcription",
                        meetingId, savedSegments.size());
            } else {
                updateStatus(meetingId, MeetingStatus.TRANSCRIBING);

                List<TranscriptSegment> segments;
                int durationSeconds;

                if (aiServiceConfig.isPythonBackend()) {
                    log.info("Running transcription via Python ai-service (AI_BACKEND=python)");
                    try {
                        Map<String, Object> resp = aiServiceClient.transcribe(audioPath);
                        durationSeconds = ((Number) resp.getOrDefault("duration_seconds", 0)).intValue();
                        @SuppressWarnings("unchecked")
                        List<Map<String, Object>> rawSegments = (List<Map<String, Object>>) resp.get("segments");
                        segments = mapPythonSegments(meeting, rawSegments);
                    } catch (Exception e) {
                        log.warn("Python transcription failed, falling back to Java pipeline: {}", e.getMessage());
                        TranscriptionService.TranscriptionResult fallback =
                                transcriptionService.transcribe(audioPath, meeting.getTitle());
                        segments = fallback.segments();
                        durationSeconds = fallback.durationSeconds();
                    }
                } else {
                    log.info("Running transcription via Java pipeline (AI_BACKEND=java)");
                    TranscriptionService.TranscriptionResult transcription =
                            transcriptionService.transcribe(audioPath, meeting.getTitle());
                    segments = transcription.segments();
                    durationSeconds = transcription.durationSeconds();
                }

                persistTranscriptSegments(meeting, segments);
                meeting.setDurationSeconds(durationSeconds);
                meetingRepository.save(meeting);

                log.info("Transcription saved: {} segments for meeting {}", segments.size(), meetingId);
                savedSegments = segmentRepository.findByMeetingIdOrderBySequenceAsc(meetingId);
            }

            // ── Step 2: Summarization ─────────────────────────────────
            updateStatus(meetingId, MeetingStatus.SUMMARIZING);

            if (aiServiceConfig.isPythonBackend()) {
                log.info("Running summarization via Python ai-service (AI_BACKEND=python)");
                try {
                    List<Map<String, Object>> segPayload = savedSegments.stream().map(s -> Map.<String, Object>of(
                            "start", s.getStartTime().doubleValue(),
                            "end", s.getEndTime().doubleValue(),
                            "text", s.getText(),
                            "speaker", s.getSpeakerLabel() != null ? s.getSpeakerLabel() : "Speaker"
                    )).collect(Collectors.toList());

                    Map<String, Object> req = Map.of(
                            "title", meeting.getTitle(),
                            "segments", segPayload
                    );
                    Map<String, Object> sumResp = aiServiceClient.summarize(req);
                    persistPythonSummarization(meeting, sumResp);
                } catch (Exception e) {
                    log.warn("Python summarization failed, falling back to Java pipeline: {}", e.getMessage());
                    SummarizationService.SummarizationResult fallback =
                            summarizationService.summarize(savedSegments);
                    persistSummarizationResults(meeting, fallback);
                }
            } else {
                log.info("Running summarization via Java pipeline (AI_BACKEND=java)");
                SummarizationService.SummarizationResult summaryResult =
                        summarizationService.summarize(savedSegments);
                persistSummarizationResults(meeting, summaryResult);
            }

            log.info("Summarization complete for meeting: {}", meetingId);

            // ── Step 3: Indexing for Semantic Search (RAG) ────────────
            updateStatus(meetingId, MeetingStatus.INDEXING);
            indexMeeting(meeting, savedSegments);

            // ── Step 4: Done ──────────────────────────────────────────
            updateStatus(meetingId, MeetingStatus.DONE);

        } catch (Exception e) {
            log.error("Meeting processing failed for: {}", meetingId, e);
            updateStatus(meetingId, MeetingStatus.FAILED);
        }
    }

    /**
     * Index a single meeting's segments into the vector store.
     * Guaranteed to never throw: if indexing fails, indexStatus becomes FAILED,
     * but the meeting remains in DONE state so core functionality is uninterrupted.
     */
    public void indexMeeting(Meeting meeting, List<TranscriptSegment> segments) {
        try {
            List<AiServiceIndexRequestDto.SegmentPayload> payloads = segments.stream()
                    .map(s -> new AiServiceIndexRequestDto.SegmentPayload(
                            s.getStartTime().doubleValue(),
                            s.getEndTime().doubleValue(),
                            s.getText(),
                            s.getSpeakerLabel()
                    ))
                    .collect(Collectors.toList());

            String dateStr = (meeting.getCreatedAt() != null)
                    ? meeting.getCreatedAt().toString()
                    : LocalDateTime.now().toString();

            AiServiceIndexRequestDto req = new AiServiceIndexRequestDto(
                    meeting.getId(),
                    meeting.getTitle(),
                    dateStr,
                    payloads
            );

            aiServiceClient.indexMeeting(req);
            meeting.setIndexStatus("INDEXED");
            meeting.setIndexedAt(LocalDateTime.now());
            meetingRepository.save(meeting);
            log.info("Meeting {} successfully indexed into vector store", meeting.getId());
        } catch (Exception e) {
            log.error("Indexing failed for meeting {} (meeting remains DONE): {}", meeting.getId(), e.getMessage());
            meeting.setIndexStatus("FAILED");
            meetingRepository.save(meeting);
        }
    }

    /**
     * Re-index a single meeting asynchronously.
     */
    @Async("meetingProcessingExecutor")
    public void reindexMeetingAsync(String meetingId) {
        meetingRepository.findById(meetingId).ifPresent(meeting -> {
            if (meeting.getStatus() != MeetingStatus.DONE) {
                log.warn("Meeting {} is not in DONE status ({}), skipping reindex", meetingId, meeting.getStatus());
                return;
            }
            List<TranscriptSegment> segments = segmentRepository.findByMeetingIdOrderBySequenceAsc(meetingId);
            if (segments.isEmpty()) {
                log.warn("No transcript segments found for meeting {}, skipping reindex", meetingId);
                return;
            }
            indexMeeting(meeting, segments);
        });
    }

    /**
     * Backfill / re-index all pre-existing meetings that are DONE but not yet INDEXED.
     * Returns the count of queued meetings.
     */
    public int reindexAllMeetings() {
        List<Meeting> all = meetingRepository.findAll();
        int queued = 0;
        for (Meeting m : all) {
            if (m.getStatus() == MeetingStatus.DONE && !"INDEXED".equals(m.getIndexStatus())) {
                reindexMeetingAsync(m.getId());
                queued++;
            }
        }
        log.info("Queued {} meetings for reindexing", queued);
        return queued;
    }

    @Transactional
    protected void persistTranscriptSegments(Meeting meeting, List<TranscriptSegment> segments) {
        for (TranscriptSegment segment : segments) {
            segment.setMeeting(meeting);
        }
        segmentRepository.saveAll(segments);
    }

    @Transactional
    protected void persistSummarizationResults(Meeting meeting, SummarizationService.SummarizationResult result) {
        meeting.setSummary(result.executiveSummary());
        meetingRepository.save(meeting);

        for (KeyDecision decision : result.decisions()) {
            decision.setMeeting(meeting);
        }
        decisionRepository.saveAll(result.decisions());

        for (ActionItem item : result.actionItems()) {
            item.setMeeting(meeting);
        }
        actionItemRepository.saveAll(result.actionItems());

        for (Chapter chapter : result.chapters()) {
            chapter.setMeeting(meeting);
        }
        chapterRepository.saveAll(result.chapters());
    }

    @Transactional
    protected void persistPythonSummarization(Meeting meeting, Map<String, Object> resp) {
        String summary = (String) resp.get("summary_markdown");
        meeting.setSummary(summary);
        meetingRepository.save(meeting);

        @SuppressWarnings("unchecked")
        List<Map<String, Object>> decisionsRaw = (List<Map<String, Object>>) resp.get("decisions");
        if (decisionsRaw != null) {
            List<KeyDecision> decisions = new ArrayList<>();
            for (Map<String, Object> d : decisionsRaw) {
                KeyDecision kd = new KeyDecision();
                kd.setMeeting(meeting);
                kd.setDecision((String) d.get("decision"));
                kd.setContext((String) d.get("context"));
                Number ts = (Number) d.get("source_timestamp");
                if (ts != null) kd.setSourceTimestamp(BigDecimal.valueOf(ts.doubleValue()));
                decisions.add(kd);
            }
            decisionRepository.saveAll(decisions);
        }

        @SuppressWarnings("unchecked")
        List<Map<String, Object>> actionsRaw = (List<Map<String, Object>>) resp.get("action_items");
        if (actionsRaw != null) {
            List<ActionItem> actionItems = new ArrayList<>();
            for (Map<String, Object> a : actionsRaw) {
                ActionItem ai = new ActionItem();
                ai.setMeeting(meeting);
                ai.setTask((String) a.get("task"));
                ai.setOwner((String) a.get("owner"));
                ai.setDeadline((String) a.get("deadline"));
                String prio = (String) a.getOrDefault("priority", "medium");
                try {
                    ai.setPriority(Priority.valueOf(prio.toLowerCase()));
                } catch (Exception ignored) {
                    ai.setPriority(Priority.medium);
                }
                Number ts = (Number) a.get("source_timestamp");
                if (ts != null) ai.setSourceTimestamp(BigDecimal.valueOf(ts.doubleValue()));
                actionItems.add(ai);
            }
            actionItemRepository.saveAll(actionItems);
        }

        @SuppressWarnings("unchecked")
        List<Map<String, Object>> chaptersRaw = (List<Map<String, Object>>) resp.get("chapters");
        if (chaptersRaw != null) {
            List<Chapter> chapters = new ArrayList<>();
            for (Map<String, Object> c : chaptersRaw) {
                Chapter ch = new Chapter();
                ch.setMeeting(meeting);
                ch.setTitle((String) c.get("title"));
                Number start = (Number) c.get("start_timestamp");
                ch.setStartTime(start != null ? BigDecimal.valueOf(start.doubleValue()) : BigDecimal.ZERO);
                chapters.add(ch);
            }
            chapterRepository.saveAll(chapters);
        }
    }

    private List<TranscriptSegment> mapPythonSegments(Meeting meeting, List<Map<String, Object>> raw) {
        List<TranscriptSegment> result = new ArrayList<>();
        if (raw == null) return result;
        int seq = 0;
        for (Map<String, Object> r : raw) {
            TranscriptSegment seg = new TranscriptSegment();
            seg.setMeeting(meeting);
            Number start = (Number) r.getOrDefault("start", 0.0);
            Number end = (Number) r.getOrDefault("end", 0.0);
            seg.setStartTime(BigDecimal.valueOf(start.doubleValue()));
            seg.setEndTime(BigDecimal.valueOf(end.doubleValue()));
            seg.setText((String) r.getOrDefault("text", ""));
            seg.setSpeakerLabel((String) r.getOrDefault("speaker", "Speaker"));
            seg.setSequence(seq++);
            result.add(seg);
        }
        return result;
    }

    private void updateStatus(String meetingId, MeetingStatus status) {
        meetingRepository.findById(meetingId).ifPresent(meeting -> {
            meeting.setStatus(status);
            meetingRepository.save(meeting);
            log.info("Meeting {} status → {}", meetingId, status);
        });
    }
}
