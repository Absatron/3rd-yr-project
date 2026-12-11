"""Unit tests for Track A lock parsing (TA.1 verify-env)."""

from scripts.track_a_lock_verify import parse_lock


def test_parse_lock_comment_pins_only():
    text = """# scaffold
# torch==2.1.0
# h5py==3.10.0
"""
    mode, entries = parse_lock(text)
    assert mode == "comment_pins"
    assert ("torch", "2.1.0") in entries
    assert ("h5py", "3.10.0") in entries


def test_parse_lock_post_freeze_active_lines():
    text = """# header from sbatch
torch==2.1.0
xformers==0.0.22.post7
clip @ git+https://github.com/openai/CLIP.git@a1d071733d7111c9c014f024669f959182114e33
"""
    mode, entries = parse_lock(text)
    assert mode == "frozen"
    pkgs = {p for p, _ in entries}
    assert "torch" in pkgs
    assert "xformers" in pkgs
    assert "clip" in pkgs


def test_parse_lock_empty():
    mode, entries = parse_lock("# only comments, no pins\n")
    assert mode == "empty"
    assert entries == []