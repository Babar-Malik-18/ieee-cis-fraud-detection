<?php

declare(strict_types=1);

namespace FraudApi\Service;

/**
 * Calls the Flask ML microservice over the internal Docker network (http://ml-service:5000).
 */
final class HttpMlClient implements MlClientInterface
{
    public function __construct(
        private readonly string $baseUrl,
        private readonly int $timeoutSeconds = 30,
    ) {
    }

    public function health(): array
    {
        return $this->request('GET', '/health', null, 5);
    }

    public function predict(array $features): array
    {
        return $this->request('POST', '/predict', $features, $this->timeoutSeconds);
    }

    /**
     * @param array<string, mixed>|null $payload
     *
     * @return array<string, mixed>
     */
    private function request(string $method, string $path, ?array $payload, int $timeout): array
    {
        $options = [
            'http' => [
                'method' => $method,
                'timeout' => $timeout,
                'ignore_errors' => true,
                'header' => "Accept: application/json\r\n",
            ],
        ];
        if ($payload !== null) {
            $options['http']['header'] .= "Content-Type: application/json\r\n";
            $options['http']['content'] = json_encode($payload, JSON_THROW_ON_ERROR | JSON_PRESERVE_ZERO_FRACTION);
        }

        $body = @file_get_contents($this->baseUrl . $path, false, stream_context_create($options));
        if ($body === false) {
            throw new MlServiceException('ML inference service is unreachable.');
        }

        $status = 0;
        $responseHeaders = function_exists('http_get_last_response_headers')
            ? (http_get_last_response_headers() ?? [])
            : $http_response_header;
        foreach ($responseHeaders as $line) {
            if (preg_match('#^HTTP/\S+\s+(\d{3})#', $line, $m)) {
                $status = (int) $m[1];
            }
        }

        $decoded = json_decode($body, true);
        if (!is_array($decoded)) {
            throw new MlServiceException('ML inference service returned an invalid response.', $status);
        }
        if ($status >= 400) {
            $message = is_string($decoded['error'] ?? null) ? $decoded['error'] : 'ML inference failed.';
            throw new MlServiceException($message, $status);
        }

        /** @var array<string, mixed> $decoded */
        return $decoded;
    }
}
