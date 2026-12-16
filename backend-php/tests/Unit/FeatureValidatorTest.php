<?php

declare(strict_types=1);

namespace FraudApi\Tests\Unit;

use FraudApi\Http\HttpException;
use FraudApi\Service\FeatureValidator;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

final class FeatureValidatorTest extends TestCase
{
    public function testStripsTargetLeakageColumns(): void
    {
        $clean = (new FeatureValidator())->validate([
            'transaction_amt' => 49.5,
            'card4' => 'visa',
            'is_fraud' => 1,
            'LABEL' => 'fraud',
        ]);

        self::assertSame(['transaction_amt' => 49.5, 'card4' => 'visa'], $clean);
    }

    public function testKeepsNullsForMedianImputation(): void
    {
        $clean = (new FeatureValidator())->validate(['transaction_amt' => '10', 'dist1' => null]);
        self::assertArrayHasKey('dist1', $clean);
        self::assertNull($clean['dist1']);
    }

    /**
     * @return iterable<string, array{mixed}>
     */
    public static function invalidPayloads(): iterable
    {
        yield 'not an object' => [[1, 2, 3]];
        yield 'empty' => [[]];
        yield 'string' => ['abc'];
        yield 'missing amount' => [['card4' => 'visa']];
        yield 'negative amount' => [['transaction_amt' => -5]];
        yield 'nested value' => [['transaction_amt' => 5, 'card4' => ['x']]];
        yield 'bad feature name' => [['transaction_amt' => 5, 'drop table;' => 1]];
    }

    #[DataProvider('invalidPayloads')]
    public function testRejectsInvalidPayloads(mixed $payload): void
    {
        $this->expectException(HttpException::class);
        (new FeatureValidator())->validate($payload);
    }
}
