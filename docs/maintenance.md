# Candidate maintenance

Common helpers are maintained in the source repository. The public template is
a generated snapshot, not a second automatically synchronized source of truth.

1. Review every selected source and overlay file, including link targets and notices.
2. Generate a new candidate in a fresh directory from the explicit manifest.
3. Compare `public-receipt.json` with the previous candidate. Review changed,
   added and removed files; receipt hashes have no timestamps or private source paths.
4. Run the candidate checker, unit tests, demo and both quickstarts. Record the
   receipt SHA-256 and source commit in a separate private review record.
5. Complete content and licensing review and obtain real Windows/Linux CI evidence.
   Do not mark a workflow definition or skipped job as a successful run.
6. Publish only under a separately authorized release scope, using independent
   Git history. Do not copy source refs, merge private history or change source visibility.

For public contributions, review changes and bring accepted code back into the
source before generating a replacement candidate. Do not copy personal data
back and forth. There is no automatic two-way synchronization.

The receipt is a reproducibility check, not a signature. Generated outputs use
UTF-8 and LF; do not edit them in place to bypass receipt mismatches. Export and
initialization validate paths and use exclusive writes, but do not coordinate
with hostile concurrent filesystem writers. Keep the input and output stable
while running them. On failure inspect retained output and retry in a fresh
directory; tools do not recursively remove user directories.

The checker validates the authored inline/reference-definition Markdown file
links and ordinary heading fragments, not external URLs, arbitrary HTML or the
entire Markdown language. Its secret patterns are bounded; human content review
is still required. Current source and license status is in [NOTICE](../NOTICE.md).
