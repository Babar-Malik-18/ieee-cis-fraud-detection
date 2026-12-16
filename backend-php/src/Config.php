<?php

declare(strict_types=1);

namespace FraudApi;

/**
 * Runtime configuration, read from environment variables (see .env.example).
 */
final class Config
{
    /**
     * @param list<string> $corsAllowedOrigins
     * @param list<string> $trustedProxies     CIDRs allowed to set X-Real-IP
     */
    public function __construct(
        public readonly string $appVersion,
        public readonly string $appEnv,
        public readonly string $dbPath,
        public readonly string $mlServiceUrl,
        public readonly int $mlTimeoutSeconds,
        public readonly array $corsAllowedOrigins,
        public readonly int $tokenTtlHours,
        public readonly string $catalogSeedPath,
        public readonly array $trustedProxies = [],
    ) {
    }

    public static function fromEnvironment(): self
    {
        $origins = self::csv(self::env('CORS_ALLOWED_ORIGINS', 'http://localhost:4200,http://localhost:8080'));

        return new self(
            appVersion: self::env('APP_VERSION', '1.0.0'),
            appEnv: self::env('APP_ENV', 'production'),
            dbPath: self::env('DB_PATH', __DIR__ . '/../var/app.sqlite'),
            mlServiceUrl: rtrim(self::env('ML_SERVICE_URL', 'http://ml-service:5000'), '/'),
            mlTimeoutSeconds: (int) self::env('ML_TIMEOUT_SECONDS', '30'),
            corsAllowedOrigins: $origins,
            tokenTtlHours: (int) self::env('TOKEN_TTL_HOURS', '12'),
            catalogSeedPath: self::env('CATALOG_SEED_PATH', __DIR__ . '/../database/seed/transactions_catalog.csv'),
            trustedProxies: self::csv(self::env('TRUSTED_PROXIES', '')),
        );
    }

    /**
     * @return list<string>
     */
    private static function csv(string $value): array
    {
        return array_values(array_filter(
            array_map('trim', explode(',', $value)),
            static fn (string $v): bool => $v !== ''
        ));
    }

    private static function env(string $name, string $default): string
    {
        $value = getenv($name);

        return ($value === false || $value === '') ? $default : $value;
    }
}
