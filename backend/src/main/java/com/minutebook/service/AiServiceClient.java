package com.minutebook.service;

import com.fasterxml.jackson.annotation.JsonProperty;
import com.minutebook.config.AiServiceConfig;
import com.minutebook.dto.AiServiceIndexRequestDto;
import com.minutebook.dto.SearchRequestDto;
import com.minutebook.dto.SearchResponseDto;
import com.minutebook.exception.AiServiceException;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.core.io.FileSystemResource;
import org.springframework.http.MediaType;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.stereotype.Service;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClient;

import java.nio.file.Path;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.function.Supplier;

@Service
public class AiServiceClient {

    private static final Logger log = LoggerFactory.getLogger(AiServiceClient.class);

    private final RestClient restClient;
    private final AiServiceConfig config;

    @Autowired
    public AiServiceClient(AiServiceConfig config, RestClient.Builder restClientBuilder) {
        this(config, restClientBuilder, true);
    }

    public AiServiceClient(AiServiceConfig config, RestClient.Builder restClientBuilder, boolean applyRequestFactory) {
        this.config = config;

        RestClient.Builder b = restClientBuilder
                .baseUrl(config.getUrl())
                .defaultHeader("X-Internal-Secret", config.getSecret());

        if (applyRequestFactory) {
            SimpleClientHttpRequestFactory requestFactory = new SimpleClientHttpRequestFactory();
            requestFactory.setConnectTimeout(Duration.ofSeconds(5));
            requestFactory.setReadTimeout(Duration.ofSeconds(60));
            b = b.requestFactory(requestFactory);
        }

        this.restClient = b.build();
    }

    // Constructor for testing with custom RestClient
    public AiServiceClient(RestClient restClient, AiServiceConfig config) {
        this.restClient = restClient;
        this.config = config;
    }

    private <T> T executeWithRetry(Supplier<T> action) {
        try {
            return action.get();
        } catch (ResourceAccessException e) {
            log.warn("AI service connection error ({}), retrying once...", e.getMessage());
            try {
                Thread.sleep(500);
            } catch (InterruptedException ie) {
                Thread.currentThread().interrupt();
            }
            try {
                return action.get();
            } catch (Exception ex) {
                log.error("AI service connection failed after retry: {}", ex.getMessage());
                throw new AiServiceException("Unable to reach AI service: " + ex.getMessage(), ex);
            }
        } catch (Exception e) {
            log.error("AI service request failed: {}", e.getMessage());
            throw new AiServiceException("AI service call failed: " + e.getMessage(), e);
        }
    }

    /**
     * Index meeting chunks in the vector store.
     */
    public void indexMeeting(AiServiceIndexRequestDto request) {
        executeWithRetry(() -> {
            restClient.post()
                    .uri("/v1/index")
                    .contentType(MediaType.APPLICATION_JSON)
                    .body(request)
                    .retrieve()
                    .toBodilessEntity();
            return null;
        });
        log.info("Successfully indexed meeting in AI service: {}", request.getMeetingId());
    }

    /**
     * Delete meeting chunks from the vector store (best effort).
     */
    public void deleteMeetingIndex(String meetingId) {
        try {
            restClient.delete()
                    .uri("/v1/index/{meeting_id}", meetingId)
                    .retrieve()
                    .toBodilessEntity();
            log.info("Deleted meeting index from AI service: {}", meetingId);
        } catch (Exception e) {
            log.warn("Failed to delete meeting index for {} (best-effort): {}", meetingId, e.getMessage());
        }
    }

    /**
     * Perform RAG semantic search across meetings.
     */
    public SearchResponseDto search(SearchRequestDto request) {
        FastApiAskRequest body = new FastApiAskRequest(
                request.getQuestion(),
                request.getTopK() != null ? request.getTopK() : 5,
                request.getMeetingIds(),
                request.getDateFrom(),
                request.getDateTo()
        );

        FastApiAskResponse resp = executeWithRetry(() ->
                restClient.post()
                        .uri("/v1/ask")
                        .contentType(MediaType.APPLICATION_JSON)
                        .body(body)
                        .retrieve()
                        .body(FastApiAskResponse.class)
        );

        if (resp == null) {
            return new SearchResponseDto(false, "No response from AI service.", List.of());
        }

        List<SearchResponseDto.CitationDto> citations = new ArrayList<>();
        if (resp.citations != null) {
            for (FastApiCitation c : resp.citations) {
                citations.add(new SearchResponseDto.CitationDto(
                        c.index,
                        c.meetingId,
                        c.meetingTitle,
                        c.meetingDate,
                        c.startSeconds,
                        c.endSeconds,
                        c.snippet,
                        c.similarity
                ));
            }
        }

        return new SearchResponseDto(resp.found, resp.answer, citations);
    }

    /**
     * Transcribe audio file using FastAPI Groq Whisper pipeline (Phase 6).
     */
    public Map<String, Object> transcribe(Path audioPath) {
        MultiValueMap<String, Object> body = new LinkedMultiValueMap<>();
        body.add("file", new FileSystemResource(audioPath.toFile()));

        SimpleClientHttpRequestFactory longFactory = new SimpleClientHttpRequestFactory();
        longFactory.setConnectTimeout(Duration.ofSeconds(10));
        longFactory.setReadTimeout(Duration.ofMinutes(5));

        return executeWithRetry(() ->
                restClient.post()
                        .uri("/v1/transcribe")
                        .contentType(MediaType.MULTIPART_FORM_DATA)
                        .body(body)
                        .retrieve()
                        .body(Map.class)
        );
    }

    /**
     * Summarize transcript segments using FastAPI 4-stage chain (Phase 6).
     */
    public Map<String, Object> summarize(Map<String, Object> payload) {
        return executeWithRetry(() ->
                restClient.post()
                        .uri("/v1/summarize")
                        .contentType(MediaType.APPLICATION_JSON)
                        .body(payload)
                        .retrieve()
                        .body(Map.class)
        );
    }

    // --- Internal DTOs for FastAPI wire format mapping ---

    public static class FastApiAskRequest {
        public String question;
        @JsonProperty("top_k")
        public int topK;
        @JsonProperty("meeting_ids")
        public List<String> meetingIds;
        @JsonProperty("date_from")
        public String dateFrom;
        @JsonProperty("date_to")
        public String dateTo;

        public FastApiAskRequest(String question, int topK, List<String> meetingIds, String dateFrom, String dateTo) {
            this.question = question;
            this.topK = topK;
            this.meetingIds = meetingIds;
            this.dateFrom = dateFrom;
            this.dateTo = dateTo;
        }
    }

    public static class FastApiAskResponse {
        public boolean found;
        public String answer;
        public List<FastApiCitation> citations;
    }

    public static class FastApiCitation {
        public int index;
        @JsonProperty("meeting_id")
        public String meetingId;
        @JsonProperty("meeting_title")
        public String meetingTitle;
        @JsonProperty("meeting_date")
        public String meetingDate;
        @JsonProperty("start_seconds")
        public Double startSeconds;
        @JsonProperty("end_seconds")
        public Double endSeconds;
        public String snippet;
        public Double similarity;
    }
}
