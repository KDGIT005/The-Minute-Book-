package com.minutebook.controller;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.minutebook.dto.SearchRequestDto;
import com.minutebook.dto.SearchResponseDto;
import com.minutebook.exception.AiServiceException;
import com.minutebook.repository.ActionItemRepository;
import com.minutebook.repository.MeetingRepository;
import com.minutebook.service.AiServiceClient;
import com.minutebook.service.AudioStorageService;
import com.minutebook.service.ExportService;
import com.minutebook.service.MeetingProcessingService;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.Mockito;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

import java.util.List;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

class MeetingSearchControllerTest {

    private MockMvc mockMvc;
    private AiServiceClient aiServiceClient;
    private MeetingProcessingService processingService;
    private MeetingRepository meetingRepository;
    private ObjectMapper objectMapper = new ObjectMapper();

    @BeforeEach
    void setUp() {
        meetingRepository = Mockito.mock(MeetingRepository.class);
        ActionItemRepository actionItemRepository = Mockito.mock(ActionItemRepository.class);
        AudioStorageService audioStorageService = Mockito.mock(AudioStorageService.class);
        processingService = Mockito.mock(MeetingProcessingService.class);
        ExportService exportService = Mockito.mock(ExportService.class);
        aiServiceClient = Mockito.mock(AiServiceClient.class);

        MeetingController controller = new MeetingController(
                meetingRepository,
                actionItemRepository,
                audioStorageService,
                processingService,
                exportService,
                aiServiceClient
        );

        mockMvc = MockMvcBuilders.standaloneSetup(controller).build();
    }

    @Test
    void testSearchValidationQuestionTooShort() throws Exception {
        SearchRequestDto req = new SearchRequestDto("hi", null, null, null, 5);

        mockMvc.perform(post("/api/meetings/search")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(req)))
                .andExpect(status().isBadRequest());
    }

    @Test
    void testSearchSuccessReturns200WithCitations() throws Exception {
        SearchRequestDto req = new SearchRequestDto("What were the key decisions?", null, null, null, 5);
        SearchResponseDto.CitationDto citation = new SearchResponseDto.CitationDto(
                1, "m1", "Strategy Sync", "2026-03-20", 10.0, 30.0, "Approved budget.", 0.92
        );
        SearchResponseDto resp = new SearchResponseDto(true, "Budget was approved [1].", List.of(citation));

        when(aiServiceClient.search(any(SearchRequestDto.class))).thenReturn(resp);

        mockMvc.perform(post("/api/meetings/search")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(req)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.found").value(true))
                .andExpect(jsonPath("$.answer").value("Budget was approved [1]."))
                .andExpect(jsonPath("$.citations[0].meetingId").value("m1"))
                .andExpect(jsonPath("$.citations[0].similarity").value(0.92));
    }

    @Test
    void testSearchNotFoundReturns200WithFoundFalse() throws Exception {
        SearchRequestDto req = new SearchRequestDto("What about unrelated topic?", null, null, null, 5);
        SearchResponseDto resp = new SearchResponseDto(false, "I couldn't find this in your meetings.", List.of());

        when(aiServiceClient.search(any(SearchRequestDto.class))).thenReturn(resp);

        mockMvc.perform(post("/api/meetings/search")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(req)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.found").value(false))
                .andExpect(jsonPath("$.citations").isEmpty());
    }

    @Test
    void testSearchAiServiceDownMapsTo503() throws Exception {
        SearchRequestDto req = new SearchRequestDto("What were the key decisions?", null, null, null, 5);

        when(aiServiceClient.search(any(SearchRequestDto.class)))
                .thenThrow(new AiServiceException("Connection refused to AI microservice"));

        mockMvc.perform(post("/api/meetings/search")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(req)))
                .andExpect(status().isServiceUnavailable());
    }
}
