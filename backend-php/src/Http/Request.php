<?php

declare(strict_types=1);

namespace FraudApi\Http;

/**
 * Immutable HTTP request value object.
 */
final class Request
{
    /**
     * @param array<string, string> $query
     * @param array<string, string> $headers  Header names are lower-cased.
     */
    public function __construct(
        public readonly string $method,
        public readonly string $path,
        public readonly array $query = [],
        public readonly array $headers = [],
        public readonly string $rawBody = '',
        public readonly string $remoteAddr = '127.0.0.1',
    ) {
    }

    public static function fromGlobals(): self
    {
        $headers = [];
        if (function_exists('getallheaders')) {
            foreach (getallheaders() as $name => $value) {
                $headers[strtolower((string) $name)] = (string) $value;
            }
        }
        foreach ($_SERVER as $key => $value) {
            if (is_string($value) && str_starts_with($key, 'HTTP_')) {
                $name = strtolower(str_replace('_', '-', substr($key, 5)));
                $headers[$name] ??= $value;
            }
        }
        if (isset($_SERVER['CONTENT_TYPE']) && is_string($_SERVER['CONTENT_TYPE'])) {
            $headers['content-type'] ??= $_SERVER['CONTENT_TYPE'];
        }

        $uri = is_string($_SERVER['REQUEST_URI'] ?? null) ? $_SERVER['REQUEST_URI'] : '/';
        $path = parse_url($uri, PHP_URL_PATH);
        $query = [];
        foreach ($_GET as $key => $value) {
            if (is_string($value)) {
                $query[(string) $key] = $value;
            }
        }

        return new self(
            method: strtoupper(is_string($_SERVER['REQUEST_METHOD'] ?? null) ? $_SERVER['REQUEST_METHOD'] : 'GET'),
            path: is_string($path) && $path !== '' ? $path : '/',
            query: $query,
            headers: $headers,
            rawBody: (string) file_get_contents('php://input'),
            remoteAddr: is_string($_SERVER['REMOTE_ADDR'] ?? null) ? $_SERVER['REMOTE_ADDR'] : 'unknown',
        );
    }

    public function header(string $name): ?string
    {
        return $this->headers[strtolower($name)] ?? null;
    }

    /**
     * Client IP used for rate limiting. Defaults to the socket peer (REMOTE_ADDR).
     * X-Real-IP is honoured only when the peer is an explicitly trusted reverse proxy
     * (TRUSTED_PROXIES, empty by default) - i.e. the frontend nginx container, which
     * overwrites the header with the real client address.
     *
     * @param list<string> $trustedProxies CIDR list
     */
    public function clientIp(array $trustedProxies = []): string
    {
        if ($trustedProxies !== [] && IpAddress::inAny($this->remoteAddr, $trustedProxies)) {
            $forwarded = trim((string) $this->header('x-real-ip'));
            if ($forwarded !== '' && filter_var($forwarded, FILTER_VALIDATE_IP) !== false) {
                return $forwarded;
            }
        }

        return $this->remoteAddr;
    }

    public function bearerToken(): ?string
    {
        $auth = $this->header('authorization');
        if ($auth === null || !preg_match('/^Bearer\s+([A-Za-z0-9]+)$/', trim($auth), $m)) {
            return null;
        }

        return $m[1];
    }

    /**
     * Decodes the JSON body.
     *
     * @return array<string, mixed>
     *
     * @throws HttpException when the body is not a JSON object
     */
    public function json(): array
    {
        if (trim($this->rawBody) === '') {
            throw new HttpException(400, 'Request body must be a JSON object.');
        }
        try {
            $data = json_decode($this->rawBody, true, 32, JSON_THROW_ON_ERROR);
        } catch (\JsonException) {
            throw new HttpException(400, 'Malformed JSON payload.');
        }
        if (!is_array($data) || array_is_list($data)) {
            throw new HttpException(400, 'Request body must be a JSON object.');
        }

        /** @var array<string, mixed> $data */
        return $data;
    }

    public function queryInt(string $name, int $default, int $min, int $max): int
    {
        $raw = $this->query[$name] ?? null;
        if ($raw === null || !preg_match('/^\d+$/', $raw)) {
            return $default;
        }

        return max($min, min($max, (int) $raw));
    }
}
