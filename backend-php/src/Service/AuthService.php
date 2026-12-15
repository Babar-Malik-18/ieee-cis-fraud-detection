<?php

declare(strict_types=1);

namespace FraudApi\Service;

use FraudApi\Http\HttpException;
use FraudApi\Http\Request;
use FraudApi\Repository\LoginThrottle;
use FraudApi\Repository\TokenRepository;
use FraudApi\Repository\UserRepository;

/**
 * Registration, login and bearer-token authentication.
 */
final class AuthService
{
    /** Every password hash uses bcrypt at this cost, so verify work is identical for all accounts. */
    public const HASH_OPTIONS = ['cost' => 12];

    /**
     * Precomputed bcrypt hash (cost 12) of a random throw-away secret. Used for unknown
     * accounts so a failed sign-in always performs exactly one equally-expensive verify.
     */
    private const DUMMY_HASH = '$2y$12$O9QKKTVSSYHOctGCQUN6s.qHRl5HKP9pQjufOJKd67SVTxt5N38sO';

    public function __construct(
        private readonly UserRepository $users,
        private readonly TokenRepository $tokens,
        private readonly LoginThrottle $throttle,
        private readonly int $tokenTtlHours,
    ) {
    }

    /**
     * @param array<string, mixed> $input
     *
     * @return array{user: array<string, mixed>, token: string, expires_at: string}
     */
    public function register(array $input): array
    {
        $name = trim(is_string($input['name'] ?? null) ? $input['name'] : '');
        $email = strtolower(trim(is_string($input['email'] ?? null) ? $input['email'] : ''));
        $password = is_string($input['password'] ?? null) ? $input['password'] : '';

        $errors = [];
        if ($name === '' || mb_strlen($name) > 80) {
            $errors['name'] = 'Name is required (max 80 characters).';
        }
        if (filter_var($email, FILTER_VALIDATE_EMAIL) === false || strlen($email) > 120) {
            $errors['email'] = 'A valid email address is required.';
        }
        if (strlen($password) < 8 || strlen($password) > 128) {
            $errors['password'] = 'Password must be 8-128 characters long.';
        }
        if ($errors !== []) {
            throw new HttpException(422, 'Validation failed.', $errors);
        }
        if ($this->users->emailExists($email)) {
            throw new HttpException(409, 'An account with this email already exists.');
        }

        $user = $this->users->create($name, $email, password_hash($password, PASSWORD_BCRYPT, self::HASH_OPTIONS));
        $token = $this->tokens->issue($user['id'], $this->tokenTtlHours);

        return ['user' => $user, 'token' => $token['token'], 'expires_at' => $token['expires_at']];
    }

    /**
     * @param array<string, mixed> $input
     *
     * @return array{user: array<string, mixed>, token: string, expires_at: string}
     */
    public function login(array $input, string $clientIp = 'unknown'): array
    {
        $email = strtolower(trim(is_string($input['email'] ?? null) ? $input['email'] : ''));
        $password = is_string($input['password'] ?? null) ? $input['password'] : '';

        // Reserve the attempt atomically *before* checking the password.
        $retryAfter = $this->throttle->reserveAttempt($email, $clientIp);
        if ($retryAfter > 0) {
            throw new HttpException(429, 'Too many failed sign-in attempts. Try again later.', ['retry_after_seconds' => $retryAfter]);
        }

        $record = $email === '' ? null : $this->users->findByEmailWithHash($email);
        // Exactly one password_verify on every path (dummy hash for unknown accounts) so the
        // response time does not reveal whether an email is registered.
        $valid = password_verify($password, $record['password_hash'] ?? self::DUMMY_HASH);
        if ($record === null || !$valid) {
            error_log('[backend-php] failed login attempt from ' . $clientIp);
            throw new HttpException(401, 'Invalid email or password.');
        }
        $this->throttle->clear($email, $clientIp);
        if (password_needs_rehash($record['password_hash'], PASSWORD_BCRYPT, self::HASH_OPTIONS)) {
            $this->users->updatePasswordHash($record['id'], password_hash($password, PASSWORD_BCRYPT, self::HASH_OPTIONS));
        }
        unset($record['password_hash']);

        $this->tokens->purgeExpired();
        $token = $this->tokens->issue($record['id'], $this->tokenTtlHours);

        return ['user' => $record, 'token' => $token['token'], 'expires_at' => $token['expires_at']];
    }

    /**
     * @return array{id: int, name: string, email: string, role: string, created_at: string}
     */
    public function requireUser(Request $request): array
    {
        $token = $request->bearerToken();
        $userId = $token === null ? null : $this->tokens->userIdForToken($token);
        $user = $userId === null ? null : $this->users->findById($userId);
        if ($user === null) {
            throw new HttpException(401, 'Authentication required. Please sign in.');
        }

        return $user;
    }

    public function logout(Request $request): void
    {
        $token = $request->bearerToken();
        if ($token !== null) {
            $this->tokens->revoke($token);
        }
    }
}
