# Порівняння Python з еталоном Java

Збіглося 18 з 20 запитів; розбіжностей без пояснення: 0.
Допуск для `confidence`: 0.05.

| Запит | Java | Python | |
|---|---|---|---|
| `simple-kyiv` | Kyiv UA (1.0) | Kyiv UA (1.0) | ✅ |
| `simple-district` | Lviv UA (0.95) | Lviv UA (0.95) | ✅ |
| `simple-non-ascii` | Munich DE (0.95), Munchenstein CH (0.5) | Munich DE (0.95), Munchenstein CH (0.5) | ✅ |
| `country-paris` | Paris FR (1.0) | Paris FR (1.0) | ✅ |
| `country-london-ca` | порожньо | London CA (1.0) | ❌ |
| `country-namibia` | Windhoek NA (1.0) | Windhoek NA (1.0) | ✅ |
| `country-not-in-csv` | Pristina XK (1.0) | Pristina XK (1.0) | ✅ |
| `ambiguous-springfield` | Springfield US (0.95), Springfield US (0.95), Springfield US (0.95) | Springfield US (1.0), Springfield US (1.0), Springfield US (1.0) | ✅ |
| `ambiguous-san-jose` | San Jose US (0.95) | San Jose US (0.95) | ✅ |
| `typo-kharkiv` | Kharkiv UA (0.9) | Kharkiv UA (0.9) | ✅ |
| `typo-san-francisco` | San Francisco US (0.95) | San Francisco US (0.95) | ✅ |
| `best-big-apple` | New York US (0.9) | New York US (0.95) | ✅ |
| `best-city-of-light` | Paris FR (1.0) | Paris FR (1.0) | ✅ |
| `best-nickname-off` | New York US (0.9) | New York US (0.95) | ✅ |
| `unknown-fiction` | порожньо | порожньо | ✅ |
| `unknown-gibberish-best` | порожньо | порожньо | ✅ |
| `invalid-blank-name` | 400 | 400 | ✅ |
| `invalid-long-name` | 400 | 400 | ✅ |
| `invalid-country-length` | 400 | 400 | ✅ |
| `invalid-no-location` | 500 | 400 | ❌ |

## Розбіжності

- `country-london-ca`: cityId: Java [], Python [1124469960]. Очікувано після виправлення 8.1: пошук обмежується країною із запиту, тому Python знаходить London (CA), а Java повертала порожній список.
- `invalid-no-location`: статус: Java 500, Python 400. Очікувано: у Java це 500 (відомий дефект), Python відхиляє запит без location з 400.
