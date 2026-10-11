"""Exact deterministic edits; uncertainty is an error, never a fuzzy repair."""

def substitute(text,old,new):
    count=text.count(old)
    if not old or count!=1:
        raise ValueError(f"Expected exactly one amendment precondition; found {count}")
    return text.replace(old,new,1)

def insert_after(text,anchor,insertion):
    return substitute(text,anchor,anchor+insertion)

def omit(text,old):
    return substitute(text,old,"")


def apply_operations(text,operations):
    """Apply an explicit sourced recipe atomically; unsupported steps stop it."""
    import hashlib
    original=text
    for operation in operations:
        if not operation.get("sources") or not operation.get("effective_on"):
            raise ValueError("Unsourced or undated operation")
        expected=operation.get("input_sha256")
        if expected and hashlib.sha256(text.encode()).hexdigest()!=expected:
            raise ValueError("Operation input hash mismatch")
        kind=operation["kind"]
        if kind in ("substitute","renumber"):
            text=substitute(text,operation["old"],operation["new"])
        elif kind=="insert_after":text=insert_after(text,operation["anchor"],operation["insertion"])
        elif kind=="omit":text=omit(text,operation["old"])
        elif kind=="replace_whole":
            if text!=operation["old"]:raise ValueError("Whole substitution precondition mismatch")
            text=operation["new"]
        elif kind=="global_substitute":
            old=operation["old"];count=text.count(old)
            if not old or count!=operation.get("occurrences") or count<1:raise ValueError("Global substitution precondition mismatch")
            text=text.replace(old,operation["new"])
        else:raise ValueError(f"Unsupported operation: {kind}")
        expected=operation.get("output_sha256")
        if expected and hashlib.sha256(text.encode()).hexdigest()!=expected:
            raise ValueError("Operation output hash mismatch")
    return text
