# Go public contract during rename

A semantic rename can update callers in one repository but still break external packages. For a compatibility release, retain the previous exported name as an alias when it must remain the same type; a distinct defined type does not preserve assignment compatibility or the method set. Keep documented JSON tags stable. Test a separate consumer importing both names, passing the old value to the new API, invoking an existing method, and comparing an exact encoded value. Deliberately change the alias to a distinct type or rename a tag and confirm the corresponding check detects the regression. Run the existing local Go toolchain and fixtures without acquiring dependencies or publishing anything; if the compiler cannot be used, mark this proof blocked.

Run `python references/test_go_alias_consumer.py` from the skill folder. It uses a disposable, dependency-free Go module; a compiler that is absent or not identified by the version probe is explicitly skipped.

Reference for the semantic-refactor approach: [Samber Go refactoring, pinned MIT source](https://github.com/samber/cc-skills-golang/blob/545e9d9aaf00df6a5ac8ff6c7bb3f977a6621bbf/skills/golang-refactoring/SKILL.md). This is an original compatibility checklist, not a copied implementation.
