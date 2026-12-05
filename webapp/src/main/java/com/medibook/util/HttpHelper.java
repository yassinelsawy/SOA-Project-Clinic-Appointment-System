
package com.medibook.util;

import com.medibook.config.AppConfig;
import com.google.gson.Gson;
import com.google.gson.JsonElement;
import com.google.gson.JsonNull;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;

public final class HttpHelper {

    private static final Gson GSON = new Gson();

    private static final HttpClient CLIENT = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(AppConfig.getHttpTimeoutSeconds())).build();

    private HttpHelper() {
        // private constructor to prevent instantiation
    }

    public static JsonElement getJson(
            String serviceBaseUrl,
            String endpoint
    ) throws ServiceException {

        return sendJson(
                "GET",
                serviceBaseUrl,
                endpoint,
                null
        );
    }

    public static JsonElement postJson(
            String serviceBaseUrl,
            String endpoint,
            JsonElement body
    ) throws ServiceException {

        return sendJson(
                "POST",
                serviceBaseUrl,
                endpoint,
                body
        );
    }

    public static JsonElement putJson(
            String serviceBaseUrl,
            String endpoint,
            JsonElement body
    ) throws ServiceException {

        return sendJson(
                "PUT",
                serviceBaseUrl,
                endpoint,
                body
        );
    }

    private static JsonElement sendJson(
            String method,
            String serviceBaseUrl,
            String endpoint,
            JsonElement body
    ) throws ServiceException {

        String fullUrl =
                serviceBaseUrl.replaceAll("/+$", "")
                        + "/"
                        + endpoint.replaceAll("^/+", "");

        try {

            HttpRequest.Builder builder =
                    HttpRequest.newBuilder()
                            .uri(URI.create(fullUrl))
                            .timeout(
                                    Duration.ofSeconds(
                                            AppConfig.getHttpTimeoutSeconds()
                                    )
                            )
                            .header("Accept", "application/json");

            if ("GET".equals(method)) {

                builder.GET();

            } else {

                String jsonBody =
                        body == null
                                ? "{}"
                                : GSON.toJson(body);

                builder.header(
                        "Content-Type",
                        "application/json"
                );

                if ("POST".equals(method)) {

                    builder.POST(
                            HttpRequest.BodyPublishers.ofString(jsonBody)
                    );

                } else if ("PUT".equals(method)) {

                    builder.PUT(
                            HttpRequest.BodyPublishers.ofString(jsonBody)
                    );

                } else {

                    throw new IllegalArgumentException(
                            "Unsupported HTTP method: " + method
                    );
                }
            }

            HttpRequest request = builder.build();

            HttpResponse<String> response =
                    CLIENT.send(
                            request,
                            HttpResponse.BodyHandlers.ofString()
                    );

            int statusCode = response.statusCode();

            String responseBody = response.body();

            JsonElement json;

            try {

                if (responseBody == null
                        || responseBody.trim().isEmpty()) {

                    json = JsonNull.INSTANCE;

                } else {

                    json = JsonParser.parseString(responseBody);
                }

            } catch (Exception exception) {

                throw new ServiceException(
                        502,
                        "The service returned an invalid JSON response.",
                        exception
                );
            }

            if (statusCode < 200 || statusCode >= 300) {

                throw new ServiceException(
                        statusCode,
                        extractErrorMessage(json)
                );
            }

            return json;

        } catch (java.net.http.HttpTimeoutException exception) {

            throw serviceUnavailable(exception);

        } catch (IOException exception) {

            throw serviceUnavailable(exception);

        } catch (InterruptedException exception) {

            Thread.currentThread().interrupt();

            throw serviceUnavailable(exception);

        } catch (IllegalArgumentException exception) {

            throw new ServiceException(
                    500,                
                    "The service request could not be constructed.",
                    exception
            );
        }
    }

    private static ServiceException serviceUnavailable(Throwable cause) {
        return new ServiceException(
                503,
                "This service is temporarily unavailable, please try again",
                cause
        );
    }

    private static String extractErrorMessage(
            JsonElement json
    ) {

        try {

            if (json != null && json.isJsonObject()) {

                JsonObject root = json.getAsJsonObject();

                if (root.has("error")
                        && root.get("error").isJsonObject()) {

                    JsonObject error =
                            root.getAsJsonObject("error");

                    if (error.has("message")) {

                        return error.get("message").getAsString();
                    }
                }
            }

        } catch (Exception ignored) {
            // Fall back to a generic message.
        }

        return "The requested operation could not be completed.";
    }
}
