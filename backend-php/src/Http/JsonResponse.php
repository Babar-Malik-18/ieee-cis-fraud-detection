<?php

declare(strict_types=1);

namespace FraudApi\Http;

/**
 * JSON HTTP response.
 */
final class JsonResponse
{
    /**
     * @param array<string, mixed>|null $body
     * @param array<string, string>      $headers
     */
    public function __construct(
        public readonly int $status = 200,
        public readonly ?array $body = [],
        private array $headers = [],
    ) {
    }

    /**
     * @param array<string, mixed> $details
     */
    public static function error(int $status, string $message, array $details = []): self
    {
        $body = ['error' => $message];
        if ($details !== []) {
            $body['details'] = $details;
        }

        return new self($status, $body);
    }

    public function withHeader(string $name, string $value): self
    {
        $clone = clone $this;
        $clone->headers[$name] = $value;

        return $clone;
    }

    /**
     * @return array<string, string>
     */
    public function headers(): array
    {
        return $this->headers;
    }

    public function encodedBody(): string
    {
        if ($this->body === null) {
            return '';
        }

        return (string) json_encode($this->body, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE | JSON_PRESERVE_ZERO_FRACTION);
    }

    public function send(): void
    {
        http_response_code($this->status);
        if ($this->body !== null) {
            header('Content-Type: application/json; charset=utf-8');
        }
        foreach ($this->headers as $name => $value) {
            header($name . ': ' . $value);
        }
        echo $this->encodedBody();
    }
}
