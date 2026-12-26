#!/usr/bin/env python3
"""rename_lesson: misspelt official renamed names are never learned as another street."""
import sys
sys.path.insert(0, ".")
# a misspelt official old name (Серафимовича → Ганни Барвінок) never becomes a rule for some other street people went to next
import bot as _b
_b.learn_alias = lambda a, c: (_ for _ in ()).throw(AssertionError("must not learn"))
_st = {}
for _h in "abcd":
    _b.rename_lesson(_st, _h, "сирофимовича", "Достоєвського")
assert not _st.get("ren"), _st
print("ok renames-guard")
