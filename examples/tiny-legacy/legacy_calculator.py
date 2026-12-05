"""Tiny legacy fixture for smoke-testing the Devin adapter."""


def normalize_total_cents(dollars: str) -> int:
    """Convert a decimal dollar string to cents using legacy rounding rules."""
    sign = -1 if dollars.startswith("-") else 1
    cleaned = dollars.lstrip("+-")
    whole, _, fraction = cleaned.partition(".")
    fraction = (fraction + "00")[:2]
    return sign * (int(whole or "0") * 100 + int(fraction))


def main() -> None:
    print(normalize_total_cents("12.30"))


if __name__ == "__main__":
    main()
