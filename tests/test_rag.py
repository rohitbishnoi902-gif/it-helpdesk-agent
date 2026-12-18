from helpdesk.rag import POLICY_DIR, chunk


def test_chunk_respects_size():
    assert chunk("a b c d e", 2) == ["a b", "c d", "e"]


def test_policies_exist():
    assert len(list(POLICY_DIR.glob("*.md"))) == 5
