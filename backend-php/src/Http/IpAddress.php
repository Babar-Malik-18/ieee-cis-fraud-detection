<?php

declare(strict_types=1);

namespace FraudApi\Http;

/**
 * IP helpers for trusted-proxy checks and rate-limit keys.
 */
final class IpAddress
{
    /**
     * @param list<string> $cidrs e.g. ["172.28.0.10/32", "10.0.0.0/8"]
     */
    public static function inAny(string $ip, array $cidrs): bool
    {
        foreach ($cidrs as $cidr) {
            if (self::inCidr($ip, $cidr)) {
                return true;
            }
        }

        return false;
    }

    public static function inCidr(string $ip, string $cidr): bool
    {
        [$subnet, $bits] = array_pad(explode('/', trim($cidr), 2), 2, null);
        $ipBin = @inet_pton($ip);
        $subnetBin = @inet_pton((string) $subnet);
        if ($ipBin === false || $subnetBin === false || strlen($ipBin) !== strlen($subnetBin)) {
            return false;
        }
        $maxBits = strlen($ipBin) * 8;
        $bits = $bits === null ? $maxBits : (int) $bits;
        if ($bits < 0 || $bits > $maxBits) {
            return false;
        }

        $bytes = intdiv($bits, 8);
        $remainder = $bits % 8;
        if (strncmp($ipBin, $subnetBin, $bytes) !== 0) {
            return false;
        }
        if ($remainder === 0) {
            return true;
        }
        $mask = (0xFF << (8 - $remainder)) & 0xFF;

        return (ord($ipBin[$bytes]) & $mask) === (ord($subnetBin[$bytes]) & $mask);
    }

    /**
     * Rate-limit key: IPv4 as-is, IPv6 collapsed to its /64 prefix (one subscriber allocation).
     */
    public static function throttleKey(string $ip): string
    {
        $bin = @inet_pton($ip);
        if ($bin === false || strlen($bin) !== 16) {
            return $ip;
        }
        $prefix = inet_ntop(substr($bin, 0, 8) . str_repeat("\0", 8));

        return ($prefix === false ? $ip : $prefix) . '/64';
    }
}
