package com.minutebook.dto;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

import java.util.List;

public class SearchRequestDto {

    @NotBlank(message = "Question must not be blank")
    @Size(min = 3, max = 500, message = "Question must be between 3 and 500 characters")
    private String question;

    private List<String> meetingIds;
    private String dateFrom;
    private String dateTo;

    @Min(value = 1, message = "topK must be at least 1")
    @Max(value = 10, message = "topK must be at most 10")
    private Integer topK = 5;

    public SearchRequestDto() {}

    public SearchRequestDto(String question, List<String> meetingIds, String dateFrom, String dateTo, Integer topK) {
        this.question = question;
        this.meetingIds = meetingIds;
        this.dateFrom = dateFrom;
        this.dateTo = dateTo;
        if (topK != null) {
            this.topK = topK;
        }
    }

    public String getQuestion() { return question; }
    public void setQuestion(String question) { this.question = question; }

    public List<String> getMeetingIds() { return meetingIds; }
    public void setMeetingIds(List<String> meetingIds) { this.meetingIds = meetingIds; }

    public String getDateFrom() { return dateFrom; }
    public void setDateFrom(String dateFrom) { this.dateFrom = dateFrom; }

    public String getDateTo() { return dateTo; }
    public void setDateTo(String dateTo) { this.dateTo = dateTo; }

    public Integer getTopK() { return topK; }
    public void setTopK(Integer topK) {
        if (topK != null) {
            this.topK = topK;
        }
    }
}
