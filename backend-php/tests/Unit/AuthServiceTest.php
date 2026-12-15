<?php

declare(strict_types=1);

namespace FraudApi\Tests\Unit;

use FraudApi\Database\Database;
use FraudApi\Http\HttpException;
use FraudApi\Http\Request;
use FraudApi\Repository\LoginThrottle;
use FraudApi\Repository\TokenRepository;
use FraudApi\Repository\UserRepository;
use FraudApi\Service\AuthService;
use PHPUnit\Framework\TestCase;

final class AuthServiceTest extends TestCase
{
    private AuthService $auth;

    protected function setUp(): void
    {
        $pdo = Database::connect(':memory:');
        Database::migrate($pdo);
        $this->auth = new AuthService(new UserRepository($pdo), new TokenRepository($pdo), new LoginThrottle($pdo), 1);
    }

    public function testRegisterThenLoginIssuesWorkingToken(): void
    {
        $registered = $this->auth->register(['name' => 'Ana Lyst', 'email' => 'Ana@Example.com', 'password' => 'secret-pass']);
        self::assertSame('ana@example.com', $registered['user']['email']);
        self::assertSame(64, strlen($registered['token']));

        $login = $this->auth->login(['email' => 'ana@example.com', 'password' => 'secret-pass']);
        $user = $this->auth->requireUser(new Request('GET', '/', [], ['authorization' => 'Bearer ' . $login['token']]));
        self::assertSame('Ana Lyst', $user['name']);
        self::assertArrayNotHasKey('password_hash', $login['user']);
    }

    public function testDuplicateEmailIsConflict(): void
    {
        $this->auth->register(['name' => 'A', 'email' => 'a@example.com', 'password' => 'password1']);
        try {
            $this->auth->register(['name' => 'B', 'email' => 'a@example.com', 'password' => 'password2']);
            self::fail('Expected conflict');
        } catch (HttpException $e) {
            self::assertSame(409, $e->status);
        }
    }

    public function testWeakInputIsRejectedWithFieldErrors(): void
    {
        try {
            $this->auth->register(['name' => '', 'email' => 'nope', 'password' => 'short']);
            self::fail('Expected validation error');
        } catch (HttpException $e) {
            self::assertSame(422, $e->status);
            self::assertSame(['name', 'email', 'password'], array_keys($e->details));
        }
    }

    public function testWrongPasswordIsUnauthorized(): void
    {
        $this->auth->register(['name' => 'A', 'email' => 'a@example.com', 'password' => 'password1']);
        $this->expectException(HttpException::class);
        $this->expectExceptionCode(401);
        $this->auth->login(['email' => 'a@example.com', 'password' => 'wrong-password']);
    }

    public function testRepeatedFailuresLockTheAccountEvenForTheRightPassword(): void
    {
        $this->auth->register(['name' => 'A', 'email' => 'a@example.com', 'password' => 'password1']);
        for ($i = 0; $i < LoginThrottle::MAX_FAILURES; $i++) {
            try {
                $this->auth->login(['email' => 'a@example.com', 'password' => 'guess-' . $i]);
            } catch (HttpException $e) {
                self::assertSame(401, $e->status);
            }
        }

        try {
            $this->auth->login(['email' => 'a@example.com', 'password' => 'password1']);
            self::fail('Expected lockout');
        } catch (HttpException $e) {
            self::assertSame(429, $e->status);
            self::assertGreaterThan(0, $e->details['retry_after_seconds']);
        }
    }

    public function testLogoutRevokesToken(): void
    {
        $token = $this->auth->register(['name' => 'A', 'email' => 'a@example.com', 'password' => 'password1'])['token'];
        $request = new Request('POST', '/', [], ['authorization' => 'Bearer ' . $token]);
        $this->auth->logout($request);

        $this->expectException(HttpException::class);
        $this->auth->requireUser($request);
    }
}
