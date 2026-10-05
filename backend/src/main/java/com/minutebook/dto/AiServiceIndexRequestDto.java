package com.minutebook.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import java.util.ArrayList;
import java.util.List;

public class AiServiceIndexRequestDto {

    @JsonProperty("meeting_id")
    private String meetingId;

    private String title;

    @JsonProperty("meeting_date")
    private String meetingDate;

    private List<SegmentPayload> segments = new ArrayList<>();

    public AiServiceIndexRequestDto() {}

    public AiServiceIndexRequestDto(String meetingId, String title, String meetingDate, List<SegmentPayload> segments) {
        this.meetingId = meetingId;
        this.title = title;
        this.meetingDate = meetingDate;
        this.segments = (segments != null) ? segments : new ArrayList<>();
    }

    public String getMeetingId() { return meetingId; }
    public void setMeetingId(String meetingId) { this.meetingId = meetingId; }

    public String getTitle() { return title; }
    public void setTitle(String title) { this.title = title; }

    public String getMeetingDate() { return meetingDate; }
    public void setMeetingDate(String meetingDate) { this.meetingDate = meetingDate; }

    public List<SegmentPayload> getSegments() { return segments; }
    public void setSegments(List<SegmentPayload> segments) {
        this.segments = (segments != null) ? segments : new ArrayList<>();
    }

    public static class SegmentPayload {
        private double start;
        private double end;
        private String text;
        private String speaker;

        public SegmentPayload() {}

        public SegmentPayload(double start, double end, String text, String speaker) {
            this.start = start;
            this.end = end;
            this.text = text;
            this.speaker = speaker;
        }

        public double getStart() { return start; }
        public void setStart(double start) { this.start = start; }

        public double getEnd() { return end; }
        public void setEnd(double end) { this.end = end; }

        public String getText() { return text; }
        public void setText(String text) { this.text = text; }

        public String getSpeaker() { return speaker; }
        public void setSpeaker(String speaker) { this.speaker = speaker; }
    }
}
