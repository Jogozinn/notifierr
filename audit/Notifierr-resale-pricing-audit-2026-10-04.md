# Notifierr resale pricing audit — 2026-10-04

## Summary
- Compared 50 model/storage points in `backend/data/resale_research.json` against Swappa current storage-level average sale and list prices.
- Median old-mid vs current-sale change: -12.9%.
- Mean dollar change: $-102.
- 44 of 50 points are at least 5% too high; 36 are at least 10% too high; 11 are at least 20% too high.
- Candidate pricing uses Swappa average **sale** as the expected resale midpoint, not active ask/refurb-retail pricing.

## Largest corrections

| Model | Storage | Old mid | Current avg sale | Change |
|---|---:|---:|---:|---:|
| iPhone 14 Pro | 512GB | $727 | $435 | -40.2% |
| iPhone 15 Pro | 1TB | $820 | $578 | -29.5% |
| iPhone 17 Pro | 1TB | $1448 | $1059 | -26.9% |
| iPhone 13 Pro | 1TB | $589 | $433 | -26.5% |
| iPhone 17 Pro Max | 1TB | $1598 | $1209 | -24.3% |
| iPhone 13 Pro | 128GB | $389 | $296 | -23.9% |
| iPhone 17 Pro Max | 512GB | $1455 | $1122 | -22.9% |
| iPhone 13 Pro Max | 256GB | $490 | $383 | -21.8% |
| iPhone 13 | 512GB | $437 | $347 | -20.6% |
| iPhone 13 Pro Max | 512GB | $534 | $426 | -20.2% |
| iPhone 17 Pro | 512GB | $1300 | $1038 | -20.2% |
| iPhone 13 Pro Max | 128GB | $453 | $364 | -19.6% |
| iPhone 14 | 128GB | $348 | $284 | -18.4% |
| iPhone 13 Pro | 256GB | $402 | $330 | -17.9% |
| iPhone 17 Pro Max | 256GB | $1226 | $1017 | -17.0% |

## Full comparison

| Model | Storage | Old mid | Sale avg | List avg | Δ | Candidate low/mid/high |
|---|---:|---:|---:|---:|---:|---:|
| iPhone 13 | 128GB | $282 | $245 | $282 | -13.1% | $220 / $245 / $270 |
| iPhone 13 | 256GB | $309 | $257 | $347 | -16.8% | $231 / $257 / $283 |
| iPhone 13 | 512GB | $437 | $347 | $378 | -20.6% | $312 / $347 / $378 |
| iPhone 13 Pro | 128GB | $389 | $296 | $394 | -23.9% | $266 / $296 / $326 |
| iPhone 13 Pro | 256GB | $402 | $330 | $456 | -17.9% | $297 / $330 / $363 |
| iPhone 13 Pro | 512GB | $444 | $461 | $424 | +3.8% | $415 / $461 / $461 |
| iPhone 13 Pro | 1TB | $589 | $433 | $664 | -26.5% | $390 / $433 / $476 |
| iPhone 13 Pro Max | 128GB | $453 | $364 | $453 | -19.6% | $328 / $364 / $400 |
| iPhone 13 Pro Max | 256GB | $490 | $383 | $480 | -21.8% | $345 / $383 / $421 |
| iPhone 13 Pro Max | 512GB | $534 | $426 | $522 | -20.2% | $383 / $426 / $469 |
| iPhone 13 Pro Max | 1TB | $560 | $497 | $537 | -11.2% | $447 / $497 / $537 |
| iPhone 14 | 128GB | $348 | $284 | $337 | -18.4% | $256 / $284 / $312 |
| iPhone 14 | 256GB | $363 | $318 | $345 | -12.4% | $286 / $318 / $345 |
| iPhone 14 | 512GB | $390 | $377 | $404 | -3.3% | $339 / $377 / $404 |
| iPhone 14 Pro | 128GB | $433 | $361 | $469 | -16.6% | $325 / $361 / $397 |
| iPhone 14 Pro | 256GB | $470 | $396 | $495 | -15.7% | $356 / $396 / $436 |
| iPhone 14 Pro | 512GB | $727 | $435 | $676 | -40.2% | $392 / $435 / $479 |
| iPhone 14 Pro | 1TB | $563 | $479 | $660 | -14.9% | $431 / $479 / $527 |
| iPhone 14 Pro Max | 128GB | $509 | $446 | $531 | -12.4% | $401 / $446 / $491 |
| iPhone 14 Pro Max | 256GB | $556 | $472 | $580 | -15.1% | $425 / $472 / $519 |
| iPhone 14 Pro Max | 512GB | $593 | $518 | $618 | -12.6% | $466 / $518 / $570 |
| iPhone 14 Pro Max | 1TB | $638 | $537 | $746 | -15.8% | $483 / $537 / $591 |
| iPhone 15 | 128GB | $443 | $385 | $438 | -13.1% | $346 / $385 / $424 |
| iPhone 15 | 256GB | $447 | $470 | $509 | +5.1% | $423 / $470 / $509 |
| iPhone 15 | 512GB | $544 | $505 | $474 | -7.2% | $454 / $505 / $505 |
| iPhone 15 Pro | 128GB | $561 | $491 | $562 | -12.5% | $442 / $491 / $540 |
| iPhone 15 Pro | 256GB | $573 | $531 | $588 | -7.3% | $478 / $531 / $584 |
| iPhone 15 Pro | 512GB | $636 | $562 | $666 | -11.6% | $506 / $562 / $618 |
| iPhone 15 Pro | 1TB | $820 | $578 | $665 | -29.5% | $520 / $578 / $636 |
| iPhone 15 Pro Max | 256GB | $645 | $582 | $654 | -9.8% | $524 / $582 / $640 |
| iPhone 15 Pro Max | 512GB | $711 | $626 | $722 | -12.0% | $563 / $626 / $689 |
| iPhone 15 Pro Max | 1TB | $709 | $707 | $781 | -0.3% | $636 / $707 / $778 |
| iPhone 16 | 128GB | $619 | $530 | $590 | -14.4% | $477 / $530 / $583 |
| iPhone 16 | 256GB | $663 | $599 | $666 | -9.7% | $539 / $599 / $659 |
| iPhone 16 | 512GB | $760 | $685 | $744 | -9.9% | $616 / $685 / $744 |
| iPhone 16 Pro | 128GB | $730 | $652 | $706 | -10.7% | $587 / $652 / $706 |
| iPhone 16 Pro | 256GB | $772 | $701 | $783 | -9.2% | $631 / $701 / $771 |
| iPhone 16 Pro | 512GB | $861 | $765 | $829 | -11.1% | $688 / $765 / $829 |
| iPhone 16 Pro | 1TB | $895 | $860 | $914 | -3.9% | $774 / $860 / $914 |
| iPhone 16 Pro Max | 256GB | $859 | $750 | $827 | -12.7% | $675 / $750 / $825 |
| iPhone 16 Pro Max | 512GB | $868 | $800 | $915 | -7.8% | $720 / $800 / $880 |
| iPhone 16 Pro Max | 1TB | $977 | $884 | $987 | -9.5% | $796 / $884 / $972 |
| iPhone 17 | 256GB | $743 | $729 | $787 | -1.9% | $656 / $729 / $787 |
| iPhone 17 | 512GB | $989 | $887 | $888 | -10.3% | $798 / $887 / $888 |
| iPhone 17 Pro | 256GB | $1064 | $911 | $1018 | -14.4% | $820 / $911 / $1002 |
| iPhone 17 Pro | 512GB | $1300 | $1038 | $1137 | -20.2% | $934 / $1038 / $1137 |
| iPhone 17 Pro | 1TB | $1448 | $1059 | $1400 | -26.9% | $953 / $1059 / $1165 |
| iPhone 17 Pro Max | 256GB | $1226 | $1017 | $1100 | -17.0% | $915 / $1017 / $1100 |
| iPhone 17 Pro Max | 512GB | $1455 | $1122 | $1221 | -22.9% | $1010 / $1122 / $1221 |
| iPhone 17 Pro Max | 1TB | $1598 | $1209 | $1465 | -24.3% | $1088 / $1209 / $1330 |

## Important implementation finding
`backend/scorer.py` uses `good.mid` directly as `resale_value`, and profit is `resale - acquisition cost - parts - risk_buffer`. The current calculation does not subtract selling-platform fees or outbound shipping. That is separate from the stale resale table and should be addressed before treating projected profit as net profit.

## Candidate range methodology
- low: 90% of current Swappa average sale price
- mid: current Swappa average sale price
- high: min(current average list price, 110% of average sale), never below mid
- mint: conservative range beginning at average sale; no large automatic premium
- Existing sample sizes were cleared because they refer to May data and are not the sale counts behind the current Swappa price guide.