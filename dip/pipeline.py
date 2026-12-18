"""Runs processing steps in order and keeps every intermediate image."""


def run_pipeline(image, steps):
    """Apply `steps`, a list of (name, function) pairs, to `image`.

    Each function takes an image and returns a new one. Returns a list of
    (name, image) pairs that starts with the untouched input.
    """
    results = [("input", image)]
    for name, function in steps:
        image = function(image)
        results.append((name, image))
    return results
