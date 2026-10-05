package com.minutebook.config;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Configuration;

@Configuration
public class AiServiceConfig {

    @Value("${ai.service.url:http://localhost:8000}")
    private String url;

    @Value("${ai.service.secret:change-me-long-random}")
    private String secret;

    @Value("${ai.backend:python}")
    private String backend;

    public String getUrl() { return url; }
    public void setUrl(String url) { this.url = url; }

    public String getSecret() { return secret; }
    public void setSecret(String secret) { this.secret = secret; }

    public String getBackend() { return backend; }
    public void setBackend(String backend) { this.backend = backend; }

    public boolean isPythonBackend() {
        return "python".equalsIgnoreCase(backend);
    }
}
