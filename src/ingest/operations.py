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
