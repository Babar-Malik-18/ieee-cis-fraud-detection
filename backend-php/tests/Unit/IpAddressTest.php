<?php

declare(strict_types=1);

namespace FraudApi\Tests\Unit;

use FraudApi\Http\IpAddress;
use FraudApi\Http\Request;
use PHPUnit\Framework\TestCase;

final class IpAddressTest extends TestCase
{
    public function testCidrMatching(): void
    {
        self::assertTrue(IpAddress::inCidr('172.28.0.10', '172.28.0.10/32'));
        self::assertTrue(IpAddress::inCidr('10.1.2.3', '10.0.0.0/8'));
        self::assertTrue(IpAddress::inCidr('192.168.1.130', '192.168.1.128/25'));
        self::assertFalse(IpAddress::inCidr('192.168.1.127', '192.168.1.128/25'));
        self::assertFalse(IpAddress::inCidr('172.28.0.11', '172.28.0.10/32'));
        self::assertFalse(IpAddress::inCidr('::1', '127.0.0.1/32'));
        self::assertFalse(IpAddress::inCidr('not-an-ip', '10.0.0.0/8'));
    }

    public function testIpv6ThrottleKeyUsesSlash64(): void
    {
        self::assertSame(
            IpAddress::throttleKey('2001:db8:1:2:aaaa::1'),
            IpAddress::throttleKey('2001:db8:1:2:ffff:ffff:ffff:ffff')
        );
        self::assertSame('2001:db8:1:2::/64', IpAddress::throttleKey('2001:db8:1:2::99'));
        self::assertSame('203.0.113.5', IpAddress::throttleKey('203.0.113.5'));
    }

    public function testRealIpHeaderIgnoredUnlessPeerIsTrustedProxy(): void
    {
        $spoofed = new Request('POST', '/api/auth/login', [], ['x-real-ip' => '1.2.3.4'], '', '198.51.100.20');
        self::assertSame('198.51.100.20', $spoofed->clientIp());
        self::assertSame('198.51.100.20', $spoofed->clientIp(['172.28.0.10/32']));

        $viaProxy = new Request('POST', '/api/auth/login', [], ['x-real-ip' => '203.0.113.7'], '', '172.28.0.10');
        self::assertSame('203.0.113.7', $viaProxy->clientIp(['172.28.0.10/32']));
    }
}
