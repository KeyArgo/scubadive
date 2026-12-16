import pytest

from scubadive.codec import (
    MediaError,
    annex_b_start_code_lengths,
    decode_opus,
    encode_opus,
    frame_tokens,
    is_keyframe,
    opus_available,
    parse_annex_b,
    pcm_bytes_to_monotonic_ms,
    require_stereo_48k,
    split_annex_b,
)
from scubadive.commands import parse_command
from scubadive.drawings import DrawingError, DrawingStore
from scubadive.geometry import Picture
from scubadive.protocol import (
    EventDecoder,
    ProtocolError,
    event,
    input_text_append,
    session_created,
    task_event,
)


def test_pcm_duration_and_48k_check():
    assert pcm_bytes_to_monotonic_ms(48000 * 2 * 2) == pytest.approx(1000.0)
    require_stereo_48k(48000, 2)
    with pytest.raises(MediaError, match="48 kHz stereo PCM"):
        require_stereo_48k(44100, 2)


def test_annex_b_parsing():
    sps = b"\x67\x42\x00\x1f"
    pps = b"\x68\xce\x3c\x80"
    idr = b"\x65\x88\x84\x21"
    stream = (
        b"\x00\x00\x00\x01" + sps + b"\x00\x00\x01" + pps + b"\x00\x00\x00\x01" + idr
    )
    units = parse_annex_b(stream, "avc")
    assert [u.kind for u in units] == ["sps", "pps", "idr"]
    assert is_keyframe(units)
    assert split_annex_b(stream) == [sps, pps, idr]
    assert annex_b_start_code_lengths(stream) == [4, 3, 4]


def test_hevc_nal_types():
    stream = b"\x00\x00\x00\x01" + bytes([19 << 1]) + b"\x01\x02"
    units = parse_annex_b(stream, "hevc")
    assert units[0].nal_type == 19 and units[0].keyframe


def test_frame_tokens():
    assert frame_tokens(1024, 768) == (1024 // 14 + 1) * (768 // 14 + 1)
    assert frame_tokens(14, 14) >= 1


@pytest.mark.skipif(not opus_available(), reason="ffmpeg not installed")
def test_opus_roundtrip():
    pcm = b"\x00\x00" * 4800 * 2  # 100 ms stereo silence
    ogg = encode_opus(pcm)
    assert ogg[:4] == b"OggS"
    out = decode_opus(ogg)
    assert len(out) == len(pcm)


def test_drawings_store_basic():
    store = DrawingStore(Picture(1920, 1080))
    node = store.apply_command(parse_command("platter 10,10,100,100 id box"))
    assert node.id == "box" and node.contains(50, 50)
    store.apply_command(parse_command("rect 0,0,50,50"))
    assert len(store.nodes) == 2
    dismissed = store.dismiss_at(75, 75)
    assert [n.id for n in dismissed] == ["box"]
    store.clear()
    assert store.nodes == []


def test_drawings_update_by_id_and_label():
    store = DrawingStore(Picture(1000, 1000))
    store.apply_command(parse_command("rect 0,0,10,10 id r"))
    store.apply_command(parse_command("rect 20,20,30,30 id r"))
    assert len(store.nodes) == 1 and store.nodes[0].points == [(20, 20), (30, 30)]
    node = store.apply_command(parse_command("label 10,20 red style title1 : Hi"))
    assert node.kind == "label" and node.text == "Hi" and node.text_style == "title1"


def test_canvases_limit():
    store = DrawingStore()
    for i in range(32):
        store.add_canvas(f"c{i}")
    with pytest.raises(DrawingError, match="32 entries"):
        store.add_canvas("c32")
    assert len(store.canvas_list()) == 32
    store.close_canvas("c0")
    assert store.canvas_list()[0]["isOpen"] is False


def test_ink_selection_copy_paste():
    store = DrawingStore(Picture(1000, 1000))
    store.apply_ink(parse_command("pen2 down 10,10"))
    store.apply_ink(parse_command("pen2 move 20,20"))
    store.apply_ink(parse_command("pen2 up"))
    state = store.ink["desktop"]
    assert len(state.strokes) == 1
    store.apply_ink(parse_command("selection down 10,10"))
    store.apply_ink(parse_command("selection up 20,20"))
    assert len(state.selection) == 1
    store.apply_ink(parse_command("selection copy"))
    store.apply_ink(parse_command("selection paste 100,100"))
    assert len(state.strokes) == 2
    pasted = state.strokes[-1]
    assert pasted.points[0] == (110, 110)


def test_ink_errors():
    from scubadive.commands import CommandError

    store = DrawingStore(Picture(1000, 1000))
    with pytest.raises(DrawingError, match="Select ink before"):
        store.apply_ink(parse_command("selection copy"))
    with pytest.raises(DrawingError, match="Copy or cut ink"):
        store.apply_ink(parse_command("selection paste 1,1"))
    with pytest.raises(CommandError, match="Start with an absolute point"):
        parse_command("pen2 move")


def test_protocol_helpers_and_decoder():
    created = session_created("abc")
    assert created.to_dict()["type"] == "session.created"
    txt = input_text_append("hello")
    assert txt.to_dict()["text"] == "hello"
    te = task_event("activate", "task1")
    assert te.type == "task.activate" and te.payload["taskID"] == "task1"
    with pytest.raises(ProtocolError):
        task_event("bogus")
    dec = EventDecoder()
    assert (
        dec.decode_line(
            event("telemetry.report").encode().decode(), ["telemetry.report"]
        )
        is not None
    )
    assert dec.decode_line('{"type":"unknown.event"}', ["telemetry.report"]) is None
    assert dec.unsupported == ["unknown.event"]
    assert dec.decode_line("not json") is None
    assert len(dec.errors) == 1
