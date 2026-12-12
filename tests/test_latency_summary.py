def test_summarize_session_pairs_latency_with_turns():
    from voice_agent.cli import summarize_session

    records = [
        {"role": "config", "text": "x", "ts": 1, "session": "s", "vad": "stop_secs=0.2"},
        {"role": "assistant", "text": "Xin chào", "greeting": True},
        {"role": "latency", "text": "1.000", "seconds": 1.0},
        {"role": "user", "text": "câu 1"},
        {"role": "latency", "text": "2.000", "seconds": 2.0},
        {"role": "assistant", "text": "đáp 1", "interrupted": True},
        {"role": "user", "text": "câu 2"},
        {"role": "latency", "text": "1.000", "seconds": 1.0},
        {"role": "assistant", "text": "đáp 2"},
    ]
    s = summarize_session(records)
    assert s["config"] == {"vad": "stop_secs=0.2"}
    assert [t["latency"] for t in s["turns"]] == [2.0, 1.0]
    assert s["turns"][0]["interrupted"] and not s["turns"][1]["interrupted"]
    assert s["avg_latency"] == 1.5
