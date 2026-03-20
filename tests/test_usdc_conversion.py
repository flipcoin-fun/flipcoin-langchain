"""Thorough edge-case tests for _to_raw_usdc conversion."""

from __future__ import annotations

import pytest

from flipcoin_langchain.tools.markets import _to_raw_usdc


class TestToRawUsdcEdgeCases:
    """Edge cases for the human-readable -> raw bigint USDC conversion."""

    # -- Zero --

    def test_zero_string(self):
        assert _to_raw_usdc("0") == "0"

    def test_zero_with_decimal(self):
        assert _to_raw_usdc("0.0") == "0"

    def test_zero_with_many_decimals(self):
        assert _to_raw_usdc("0.000000") == "0"

    # -- Negative values --

    def test_negative_value(self):
        """Negative amounts produce negative raw values (SDK rejects server-side)."""
        result = _to_raw_usdc("-5.0")
        assert result == "-5000000"

    def test_negative_integer(self):
        result = _to_raw_usdc("-1")
        assert result == "-1000000"

    # -- Very large values --

    def test_ten_thousand_dollars(self):
        assert _to_raw_usdc("10000.0") == "10000000000"

    def test_one_million_dollars(self):
        assert _to_raw_usdc("1000000.0") == "1000000000000"

    # -- Very small values --

    def test_one_cent(self):
        assert _to_raw_usdc("0.01") == "10000"

    def test_one_tenth_of_cent(self):
        """Sub-cent amounts should round correctly."""
        assert _to_raw_usdc("0.001") == "1000"

    def test_one_microusdc(self):
        assert _to_raw_usdc("0.000001") == "1"

    def test_sub_microusdc_rounds_to_zero(self):
        """Amounts smaller than 1 raw unit round to 0."""
        assert _to_raw_usdc("0.0000001") == "0"

    # -- Whitespace variants --

    def test_leading_whitespace(self):
        assert _to_raw_usdc("  10.0") == "10000000"

    def test_trailing_whitespace(self):
        assert _to_raw_usdc("10.0   ") == "10000000"

    def test_both_whitespace(self):
        assert _to_raw_usdc("  10.0  ") == "10000000"

    def test_tab_whitespace(self):
        assert _to_raw_usdc("\t10.0\t") == "10000000"

    # -- Invalid inputs --

    def test_empty_string_raises(self):
        with pytest.raises(ValueError):
            _to_raw_usdc("")

    def test_whitespace_only_raises(self):
        with pytest.raises(ValueError):
            _to_raw_usdc("   ")

    def test_letters_raise(self):
        with pytest.raises(ValueError):
            _to_raw_usdc("abc")

    def test_currency_symbol_raises(self):
        with pytest.raises(ValueError):
            _to_raw_usdc("$5.0")

    def test_comma_separated_raises(self):
        with pytest.raises(ValueError):
            _to_raw_usdc("1,000.00")

    def test_multiple_dots_raises(self):
        with pytest.raises(ValueError):
            _to_raw_usdc("1.2.3")

    # -- Passthrough boundary --

    def test_boundary_999999_treated_as_human(self):
        """999999 (no decimal) is < 1_000_000 so treated as $999,999."""
        assert _to_raw_usdc("999999") == "999999000000"

    def test_boundary_1000000_passed_through(self):
        """1000000 (no decimal) is >= 1_000_000 so passed through as raw."""
        assert _to_raw_usdc("1000000") == "1000000"

    def test_large_raw_passed_through(self):
        assert _to_raw_usdc("50000000") == "50000000"

    def test_decimal_always_converts(self):
        """Even large values WITH decimal point are always converted."""
        assert _to_raw_usdc("1000000.0") == "1000000000000"

    # -- Precision edge cases --

    def test_many_decimal_places(self):
        """Extra decimal places beyond 6 are rounded."""
        result = _to_raw_usdc("1.1234567")
        assert result == "1123457"  # round(1.1234567 * 1e6) = 1123457

    def test_exact_six_decimals(self):
        assert _to_raw_usdc("1.123456") == "1123456"

    def test_trailing_zeros(self):
        assert _to_raw_usdc("5.00") == "5000000"

    def test_no_leading_zero(self):
        """'.5' is a valid float string."""
        assert _to_raw_usdc(".5") == "500000"
