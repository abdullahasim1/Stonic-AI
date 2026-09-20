"""Tests for agent messaging system."""
import time
from services.agent_messaging import AgentMessaging, AGENTS


def test_send_and_receive():
    messaging = AgentMessaging()
    msg = messaging.send("JARVIS", "ALICE", "Hello!", msg_type="info")
    assert msg.status == "pending"
    received = messaging.receive("ALICE")
    assert len(received) == 1
    assert received[0].content == "Hello!"
    assert received[0].status == "delivered"


def test_receive_only_pending():
    messaging = AgentMessaging()
    messaging.send("JARVIS", "ALICE", "msg1")
    messaging.send("JARVIS", "ALICE", "msg2")
    messaging.receive("ALICE")
    second_receive = messaging.receive("ALICE")
    assert len(second_receive) == 0


def test_delegate_creates_high_priority():
    messaging = AgentMessaging()
    msg = messaging.delegate("JARVIS", "BOB", "run tests", context={"suite": "unit"})
    assert msg.priority == "high"
    assert msg.msg_type == "delegation"
    assert msg.metadata["task_description"] == "run tests"
    assert msg.metadata["context"]["suite"] == "unit"


def test_reply_chains_correctly():
    messaging = AgentMessaging()
    original = messaging.send("JARVIS", "ALICE", "status?")
    reply = messaging.reply(original.id, "ALICE", "all good")
    assert reply.recipient == "JARVIS"
    assert reply.metadata["reply_to"] == original.id
    assert reply.priority == original.priority


def test_broadcast_sends_to_all():
    messaging = AgentMessaging()
    sent = messaging.broadcast("JARVIS", "hello everyone")
    assert len(sent) == len(AGENTS) - 1
    for msg in sent:
        assert msg.sender == "JARVIS"
        assert msg.recipient != "JARVIS"


def test_get_stats():
    messaging = AgentMessaging()
    messaging.send("JARVIS", "ALICE", "a")
    messaging.send("JARVIS", "BOB", "b", msg_type="task")
    messaging.receive("ALICE")
    stats = messaging.get_stats()
    assert stats["by_status"]["pending"] == 1
    assert stats["by_status"]["delivered"] == 1
    assert stats["by_type"]["info"] == 1
    assert stats["by_type"]["task"] == 1


def test_clear_delivered():
    messaging = AgentMessaging()
    msg = messaging.send("JARVIS", "ALICE", "old msg")
    msg.timestamp = time.time() - 7200  # 2 hours ago
    messaging.receive("ALICE")
    new_msg = messaging.send("JARVIS", "ALICE", "new msg")
    messaging.receive("ALICE")
    cleared = messaging.clear_delivered(older_than_seconds=3600)
    assert cleared == 1
    remaining = messaging.inbox("ALICE")
    assert len(remaining) == 1
    assert remaining[0].id == new_msg.id
