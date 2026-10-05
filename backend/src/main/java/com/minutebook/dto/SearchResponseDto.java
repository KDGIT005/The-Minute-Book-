package com.minutebook.dto;

import java.util.ArrayList;
import java.util.List;

public class SearchResponseDto {

    private boolean found;
    private String answer;
    private List<CitationDto> citations = new ArrayList<>();

    public SearchResponseDto() {}

    public SearchResponseDto(boolean found, String answer, List<CitationDto> citations) {
        this.found = found;
        this.answer = answer;
        this.citations = (citations != null) ? citations : new ArrayList<>();
    }

    public boolean isFound() { return found; }
    public void setFound(boolean found) { this.found = found; }

    public String getAnswer() { return answer; }
    public void setAnswer(String answer) { this.answer = answer; }

    public List<CitationDto> getCitations() { return citations; }
    public void setCitations(List<CitationDto> citations) {
        this.citations = (citations != null) ? citations : new ArrayList<>();
    }

    public static class CitationDto {
        private int index;
        private String meetingId;
        private String meetingTitle;
        private String meetingDate;
        private Double startSeconds;
        private Double endSeconds;
        private String snippet;
        private Double similarity;

        public CitationDto() {}

        public CitationDto(int index, String meetingId, String meetingTitle, String meetingDate,
                           Double startSeconds, Double endSeconds, String snippet, Double similarity) {
            this.index = index;
            this.meetingId = meetingId;
            this.meetingTitle = meetingTitle;
            this.meetingDate = meetingDate;
            this.startSeconds = startSeconds;
            this.endSeconds = endSeconds;
            this.snippet = snippet;
            this.similarity = similarity;
        }

        public int getIndex() { return index; }
        public void setIndex(int index) { this.index = index; }

        public String getMeetingId() { return meetingId; }
        public void setMeetingId(String meetingId) { this.meetingId = meetingId; }

        public String getMeetingTitle() { return meetingTitle; }
        public void setMeetingTitle(String meetingTitle) { this.meetingTitle = meetingTitle; }

        public String getMeetingDate() { return meetingDate; }
        public void setMeetingDate(String meetingDate) { this.meetingDate = meetingDate; }

        public Double getStartSeconds() { return startSeconds; }
        public void setStartSeconds(Double startSeconds) { this.startSeconds = startSeconds; }

        public Double getEndSeconds() { return endSeconds; }
        public void setEndSeconds(Double endSeconds) { this.endSeconds = endSeconds; }

        public String getSnippet() { return snippet; }
        public void setSnippet(String snippet) { this.snippet = snippet; }

        public Double getSimilarity() { return similarity; }
        public void setSimilarity(Double similarity) { this.similarity = similarity; }
    }
}
