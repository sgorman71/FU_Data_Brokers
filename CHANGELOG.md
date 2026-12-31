# Changelog

## Unreleased

### Managed deployment

- Publish tested Linux AMD64 images by commit SHA and promote their verified digests independently of release tags.

### Security

- Keep exception details and timeout output out of new failed run records. Return a generic message for unexpected HTTP 500 errors. Existing history is unchanged.

## [1.0.0-sg.1]

Stable fork baseline for the Docker wrapper. Publication requires separate approval.

### Changed

- Publish Docker images from release tags while keeping the existing registry path (`be4e0a8`).

## Selected project history

### Added

- Check pending broker forms individually or in the background (`0c9ccc0`).
- Preview and regenerate unsent drafts (`97c2985`).

### Changed

- Link each request to the appropriate broker form (`f338329`).

### Security

- Require revocable consent before sending and cap the queue of initial letters (`d4edfb0`).
