from app.api.photos import byte_range
from tests.conftest import TINY_JPEG

# Not a playable video, but enough bytes to store, serve and slice.
FAKE_MP4 = b"\x00\x00\x00\x18ftypmp42" + bytes(range(256)) * 4


def test_byte_range_parsing():
    assert byte_range("bytes=0-99", 1000) == (0, 99)
    assert byte_range("bytes=900-", 1000) == (900, 999)
    assert byte_range("bytes=-100", 1000) == (900, 999)
    assert byte_range("bytes=0-5000", 1000) == (0, 999)
    assert byte_range("bytes=500-100", 1000) is None
    assert byte_range("bytes=-", 1000) is None
    assert byte_range("items=0-1", 1000) is None


def test_fireflies_accept_videos_and_report_their_type(client, user):
    created = client.post(
        "/api/fireflies",
        data={"day": "2026-12-03", "title": "Concert"},
        files=[
            ("photos", ("a.jpg", TINY_JPEG, "image/jpeg")),
            ("photos", ("b.mp4", FAKE_MP4, "video/mp4")),
        ],
    )
    assert created.status_code == 201
    media = created.json()["media"]
    assert [m["content_type"] for m in media] == ["image/jpeg", "video/mp4"]
    assert client.get(f"/api/photos/{media[1]['id']}").content == FAKE_MP4


def test_videos_play_through_range_requests(client, user):
    created = client.post(
        "/api/fireflies",
        data={"day": "2026-12-03", "title": "Clip"},
        files=[("photos", ("b.mp4", FAKE_MP4, "video/mp4"))],
    ).json()
    url = f"/api/photos/{created['media'][0]['id']}"

    whole = client.get(url)
    assert whole.headers["accept-ranges"] == "bytes"

    part = client.get(url, headers={"Range": "bytes=0-15"})
    assert part.status_code == 206
    assert part.headers["content-range"] == f"bytes 0-15/{len(FAKE_MP4)}"
    assert part.content == FAKE_MP4[:16]

    tail = client.get(url, headers={"Range": "bytes=-4"})
    assert tail.content == FAKE_MP4[-4:]

    bad = client.get(url, headers={"Range": f"bytes={len(FAKE_MP4) + 10}-"})
    assert bad.status_code == 416


def test_blocks_still_only_take_photos(client, user):
    block = client.post(
        "/api/blocks",
        json={"day": "2026-12-03", "title": "Gym", "start_min": 600, "end_min": 660},
    ).json()
    response = client.post(
        f"/api/blocks/{block['id']}/complete", files={"photo": ("b.mp4", FAKE_MP4, "video/mp4")}
    )
    assert response.status_code == 415
