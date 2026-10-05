package com.minutebook.service;

import com.minutebook.config.AiServiceConfig;
import com.minutebook.dto.AiServiceIndexRequestDto;
import com.minutebook.dto.SearchRequestDto;
import com.minutebook.dto.SearchResponseDto;
import com.minutebook.exception.AiServiceException;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpMethod;
import org.springframework.http.MediaType;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;

import java.util.List;

import static org.junit.jupiter.api.Assertions.*;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.*;
import static org.springframework.test.web.client.response.MockRestResponseCreators.*;

class AiServiceClientTest {

    private AiServiceConfig config;
    private MockRestServiceServer mockServer;
    private AiServiceClient client;

    @BeforeEach
    void setUp() {
        config = new AiServiceConfig();
        config.setUrl("http://localhost:8000");
        config.setSecret("test-secret-123");

        RestClient.Builder builder = RestClient.builder();
        mockServer = MockRestServiceServer.bindTo(builder).build();
        client = new AiServiceClient(config, builder, false);
    }

    @Test
    void testIndexMeetingSuccess() {
        mockServer.expect(requestTo("http://localhost:8000/v1/index"))
                .andExpect(method(HttpMethod.POST))
                .andExpect(header("X-Internal-Secret", "test-secret-123"))
                .andRespond(withSuccess("{\"meeting_id\":\"m1\",\"chunks_indexed\":3}", MediaType.APPLICATION_JSON));

        AiServiceIndexRequestDto req = new AiServiceIndexRequestDto(
                "m1", "Sprint Review", "2026-03-20T10:00:00",
                List.of(new AiServiceIndexRequestDto.SegmentPayload(0.0, 10.0, "Hello team", null))
        );

        assertDoesNotThrow(() -> client.indexMeeting(req));
        mockServer.verify();
    }

    @Test
    void testSearchFoundWithCitations() {
        String mockResponseJson = """
                {
                  "found": true,
                  "answer": "The beta release is scheduled for Q3 [1].",
                  "citations": [
                    {
                      "index": 1,
                      "meeting_id": "m1",
                      "meeting_title": "Sprint Review",
                      "meeting_date": "2026-03-20",
                      "start_seconds": 12.0,
                      "end_seconds": 45.0,
                      "snippet": "We plan Q3 launch.",
                      "similarity": 0.89
                    }
                  ]
                }
                """;

        mockServer.expect(requestTo("http://localhost:8000/v1/ask"))
                .andExpect(method(HttpMethod.POST))
                .andExpect(header("X-Internal-Secret", "test-secret-123"))
                .andRespond(withSuccess(mockResponseJson, MediaType.APPLICATION_JSON));

        SearchRequestDto searchReq = new SearchRequestDto("When is beta?", null, null, null, 5);
        SearchResponseDto result = client.search(searchReq);

        assertNotNull(result);
        assertTrue(result.isFound());
        assertEquals("The beta release is scheduled for Q3 [1].", result.getAnswer());
        assertEquals(1, result.getCitations().size());

        SearchResponseDto.CitationDto citation = result.getCitations().get(0);
        assertEquals(1, citation.getIndex());
        assertEquals("m1", citation.getMeetingId());
        assertEquals("Sprint Review", citation.getMeetingTitle());
        assertEquals(12.0, citation.getStartSeconds());
        assertEquals(0.89, citation.getSimilarity());

        mockServer.verify();
    }

    @Test
    void testSearchNotFoundReturnsNormalResponse() {
        String mockNotFoundJson = """
                {
                  "found": false,
                  "answer": "I couldn't find this in your meetings.",
                  "citations": []
                }
                """;

        mockServer.expect(requestTo("http://localhost:8000/v1/ask"))
                .andExpect(method(HttpMethod.POST))
                .andExpect(header("X-Internal-Secret", "test-secret-123"))
                .andRespond(withSuccess(mockNotFoundJson, MediaType.APPLICATION_JSON));

        SearchRequestDto searchReq = new SearchRequestDto("What is the budget?", null, null, null, 5);
        SearchResponseDto result = client.search(searchReq);

        assertNotNull(result);
        assertFalse(result.isFound());
        assertTrue(result.getCitations().isEmpty());

        mockServer.verify();
    }

    @Test
    void testServer500ThrowsAiServiceException() {
        mockServer.expect(requestTo("http://localhost:8000/v1/ask"))
                .andExpect(method(HttpMethod.POST))
                .andRespond(withServerError());

        SearchRequestDto searchReq = new SearchRequestDto("What is the budget?", null, null, null, 5);

        assertThrows(AiServiceException.class, () -> client.search(searchReq));
        mockServer.verify();
    }
}
