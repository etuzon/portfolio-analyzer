"""Coordinator checks on disclosed USD millions, using exact tenths. Run with python3 check.py."""
from decimal import Decimal as D

def check(label, result, expected):
    if result != D(expected):
        raise ValueError(f"{label}: {result} != {expected}")
    print(f"{label}: {result:.1f}")

# Spirit, FY2021 Note 6, Q1 2022 Notes 6 and 22, FY2022 Notes 3 and 6.
award, received_21, received_q1, received_22 = map(D, ("75.5", "37.8", "13.7", "37.7"))
after_q1 = received_22 - received_q1
check("FY2022 receipts after Q1", after_q1, "24.0")
check("Total receipts", received_21 + received_q1 + after_q1, "75.5")
check("Closing grant receivable", award - received_21 - received_22, "0")
recognized_21 = D("41.1")
check("Implied balance at FY2021 close", award - recognized_21, "34.4")
check("Q1 2022 segment reductions", sum(map(D, ("28.4", "2.3", "1.9"))), "32.6")
note3 = D("32.6") + D("1.5")
check("FY2022 Note 3 reductions", note3, "34.1")
check("Unexplained difference across disclosures", award - recognized_21 - note3, "0.3")

# Hexcel FY2021 Item 7. Working capital is signed for its effect on cash.
cash20, cash21, wc20, wc21 = map(D, ("264.3", "151.7", "116.5", "-18.3"))
check("Operating cash change", cash21 - cash20, "-112.6")
check("Working capital cash effect change", wc21 - wc20, "-134.8")
check("FY2020 before disclosed working capital", cash20 - wc20, "147.8")
check("FY2021 before disclosed working capital", cash21 - wc21, "170.0")
check("Change before disclosed working capital", (cash21 - wc21) - (cash20 - wc20), "22.2")
