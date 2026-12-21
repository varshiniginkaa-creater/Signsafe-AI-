import re

RISK_PATTERNS = {
    "Bond / Lock-in Penalty": r"\b(bond|lock-in|liquidated damages|forfeit|penalty|indemnify|reimburse training)\b",
    "Non-Compete / Restriction": r"\b(non-compete|non compete|solicit|exclusivity|competing business|sole discretion)\b",
    "Notice & Termination Trap": r"\b(notice period|90 days|immediate termination|without cause|withhold salary|relieving letter)\b",
    "Deposit & Fee Deduction": r"\b(security deposit|non-refundable|painting charges|maintenance deduction|upfront fee|registration fee)\b",
    "Data / Privacy Permission": r"\b(contacts|gallery|call logs|third-party sharing|auto-debit|auto-renewal)\b"
}

def split_into_clauses(text: str) -> list[str]:
    raw_chunks = re.split(r'\n\s*\n|(?<=\.)\s+(?=[A-Z0-9])', text.strip())
    return [c.strip() for c in raw_chunks if len(c.strip()) > 25]

def prefilter_clauses(text: str) -> dict:
    clauses = split_into_clauses(text)
    flagged = []
    safe_count = 0

    for idx, clause in enumerate(clauses, start=1):
        matched_categories = []
        for category, pattern in RISK_PATTERNS.items():
            if re.search(pattern, clause, re.IGNORECASE):
                matched_categories.append(category)

        if matched_categories:
            flagged.append({
                "clause_id": idx,
                "text": clause,
                "triggers": matched_categories
            })
        else:
            safe_count += 1

    # Fallback: if no keywords matched, send top 5 longest clauses so short contracts still get reviewed
    if not flagged and clauses:
        flagged = [{"clause_id": i + 1, "text": c, "triggers": ["General Review"]} for i, c in enumerate(clauses[:5])]
        safe_count = max(0, len(clauses) - len(flagged))

    return {
        "total_clauses": len(clauses),
        "flagged_clauses": flagged,
        "filtered_out_count": safe_count
    }
