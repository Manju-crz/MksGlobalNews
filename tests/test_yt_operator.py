import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, call, patch

from PIL import Image

from mks10_youtuber.youtube_upload import UploadedVideo, upload_group_video
from mks10_youtuber.ytOperator import generate_group_metadata, upload_group_videos
from util.thumbnailEditor import create_thumbnail
from util.youtubeUtil.upload_video import upload_single_video, upload_video


class YouTubeOperatorTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.groups_file = self.root / "sample_duration_groups.json"
        self.template = self.root / "TitleRequestText.txt"
        self.template.write_text("Title for:\n<headlines>", encoding="utf-8")
        self.banner = self.root / "banner.png"
        Image.new("RGB", (40, 40), "green").save(self.banner)
        for target, value in (
            ("mks06_videographer.GoogleOperator.DUMPS_FOLDER", self.root),
            ("mks10_youtuber.ytOperator.TITLE_REQUEST_PATH", self.template),
            ("mks10_youtuber.ytOperator.BANNER_PATH", self.banner),
        ):
            active_patch = patch(target, value)
            active_patch.start()
            self.addCleanup(active_patch.stop)

    def write_groups(self, groups):
        self.groups_file.write_text(json.dumps(groups), encoding="utf-8")

    def create_video(self, group_number, image_color="blue"):
        folder = self.root / "FinalVideos_sample"
        folder.mkdir(exist_ok=True)
        path = folder / f"MaithiliGlobalEnglishNews_Group{group_number}.mp4"
        path.write_bytes(b"video")
        image_folder = self.root / "ImageGreet_sample"
        image_folder.mkdir(exist_ok=True)
        Image.new("RGB", (200, 100), image_color).save(
            image_folder / f"Image_Group{group_number}.png"
        )
        return path

    def test_generates_metadata_and_uploads_each_matching_video_in_order(self):
        self.write_groups({
            "group3": {
                "records": ["3 : 16:31", "17 : 12:35"],
                "headlines": ["First headline", "Second headline"],
            },
            "group4": {"records": ["4 : 19:44"], "headlines": ["Third headline"]},
        })
        video3 = self.create_video(3, "red")
        video4 = self.create_video(4, "blue")
        events = Mock()
        with (
            patch(
                "mks10_youtuber.ytOperator.generate_title_and_description",
                side_effect=[("Title 3", "Description 3"), ("Title 4", "Description 4")],
            ) as generate,
            patch(
                "mks10_youtuber.youtube_upload.upload_single_video",
                side_effect=[
                    {"success": True, "url": "https://youtube.example/3", "video_id": "id3", "thumbnail_uploaded": True, "playlist_added": True},
                    {"success": True, "url": "https://youtube.example/4", "video_id": "id4", "thumbnail_uploaded": True, "playlist_added": True},
                ],
            ) as upload,
            patch("mks10_youtuber.ytOperator.create_thumbnail", wraps=create_thumbnail) as thumbnail,
            patch("builtins.print") as print_result,
        ):
            events.attach_mock(generate, "generate")
            events.attach_mock(thumbnail, "thumbnail")
            events.attach_mock(upload, "upload")
            result = generate_group_metadata(self.groups_file.name)
            self.assertEqual(upload.call_count, 0)
            self.assertEqual(
                json.loads((self.root / "UploadedVideos_sample.json").read_text(encoding="utf-8")),
                {"group3": {"title": "Title 3", "Desription": "Description 3"},
                 "group4": {"title": "Title 4", "Desription": "Description 4"}},
            )
            upload_group_videos(self.groups_file.name)

        self.assertEqual(
            [entry[0] for entry in events.mock_calls],
            ["generate", "thumbnail", "generate", "thumbnail", "upload", "upload"],
        )
        self.assertEqual(generate.call_args_list, [
            call("Title for:\nFirst headline\nSecond headline"),
            call("Title for:\nThird headline"),
        ])
        self.assertEqual(result, {
            "group3": ("Title 3", "Description 3"),
            "group4": ("Title 4", "Description 4"),
        })
        self.assertEqual(
            json.loads((self.root / "UploadedVideos_sample.json").read_text(encoding="utf-8")),
            {
                "group3": {"title": "Title 3", "Video_ID": "id3",
                           "URL": "https://youtube.example/3", "Desription": "Description 3"},
                "group4": {"title": "Title 4", "Video_ID": "id4",
                           "URL": "https://youtube.example/4", "Desription": "Description 4"},
            },
        )
        self.assertEqual(upload.call_args_list, [
            call(video_file=str(video3), title="Title 3", description="Description 3",
                 privacy_status="public", thumbnail_file=str(
                     self.root / "Thumbnails_sample" / "Thumbnail_group3.png"),
                 add_to_playlist=True, playlist_title="Daily News Updates",
                 self_declared_made_for_kids=False, has_paid_product_placement=False,
                 contains_synthetic_media=True),
            call(video_file=str(video4), title="Title 4", description="Description 4",
                 privacy_status="public", thumbnail_file=str(
                     self.root / "Thumbnails_sample" / "Thumbnail_group4.png"),
                 add_to_playlist=True, playlist_title="Daily News Updates",
                 self_declared_made_for_kids=False, has_paid_product_placement=False,
                 contains_synthetic_media=True),
        ])
        self.assertEqual([entry.kwargs["title"] for entry in thumbnail.call_args_list],
                         ["Title 3", "Title 4"])
        self.assertEqual(print_result.call_args_list, [
            call("group3\nTitle: Title 3\nDescription: Description 3"),
            call("group4\nTitle: Title 4\nDescription: Description 4"),
            call("group3 YouTube URL: https://youtube.example/3"),
            call("group4 YouTube URL: https://youtube.example/4"),
        ])
        for group, background in (("group3", (255, 0, 0, 255)),
                                  ("group4", (0, 0, 255, 255))):
            thumbnail = self.root / "Thumbnails_sample" / f"Thumbnail_{group}.png"
            with Image.open(thumbnail) as result:
                self.assertEqual(result.size, (200, 100))
                self.assertEqual(result.getpixel((150, 20)), background)
                self.assertEqual(result.getpixel((4, 83)), (0, 128, 0, 255))

    def test_invalid_input_fails_before_generating_metadata(self):
        cases = [
            ({"group1": {"records": ["1 : 01:00"], "headlines": []}}, "one headline"),
            ({
                "group1": {"records": ["1 : 01:00"], "headlines": ["One"]},
                "group2": {"records": [], "headlines": []},
            }, "group2"),
            ({"invalid": {"records": ["1 : 01:00"], "headlines": ["One"]}}, "Invalid group name"),
        ]
        with patch("mks10_youtuber.ytOperator.generate_title_and_description") as generate:
            for groups, message in cases:
                with self.subTest(groups=groups):
                    self.write_groups(groups)
                    with self.assertRaisesRegex(ValueError, message):
                        generate_group_metadata(self.groups_file.name)
            self.write_groups({"group1": {"records": ["1 : 01:00"], "headlines": ["One"]}})
            self.template.write_text("No placeholder", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "<headlines>"):
                generate_group_metadata(self.groups_file.name)
            generate.assert_not_called()

    def test_metadata_generation_error_propagates(self):
        self.write_groups({"group1": {"records": ["1 : 01:00"], "headlines": ["One"]}})
        self.create_video(1)
        with (
            patch(
                "mks10_youtuber.ytOperator.generate_title_and_description",
                side_effect=TimeoutError("ChatGPT timed out"),
            ),
            self.assertRaisesRegex(TimeoutError, "ChatGPT timed out"),
        ):
            generate_group_metadata(self.groups_file.name)
        self.assertFalse((self.root / "Thumbnails_sample").exists())

    def test_metadata_generation_resumes_after_later_group_fails(self):
        self.write_groups({
            "group1": {"records": ["1 : 01:00"], "headlines": ["One"]},
            "group2": {"records": ["2 : 01:00"], "headlines": ["Two"]},
        })
        self.create_video(1)
        self.create_video(2)
        with (
            patch("mks10_youtuber.ytOperator.generate_title_and_description",
                  side_effect=[("First", "First description"), TimeoutError("failed")]),
            self.assertRaisesRegex(TimeoutError, "failed"),
        ):
            generate_group_metadata(self.groups_file.name)
        output = self.root / "UploadedVideos_sample.json"
        self.assertEqual(json.loads(output.read_text(encoding="utf-8")), {
            "group1": {"title": "First", "Desription": "First description"},
        })
        with patch("mks10_youtuber.ytOperator.generate_title_and_description",
                   return_value=("Second", "Second description")) as generate:
            generate_group_metadata(self.groups_file.name)
        generate.assert_called_once_with("Title for:\nTwo")
        self.assertEqual(json.loads(output.read_text(encoding="utf-8"))["group2"], {
            "title": "Second", "Desription": "Second description",
        })

    def test_metadata_generation_does_not_require_final_videos(self):
        self.write_groups({
            "group1": {"records": ["1 : 01:00"], "headlines": ["One"]},
            "group2": {"records": ["2 : 01:00"], "headlines": ["Two"]},
        })
        self.create_video(1)
        self.create_video(2)
        (self.root / "FinalVideos_sample" / "MaithiliGlobalEnglishNews_Group2.mp4").unlink()
        with (
            patch("mks10_youtuber.ytOperator.generate_title_and_description",
                  return_value=("Title", "Description")) as generate,
            patch("mks10_youtuber.youtube_upload.upload_single_video") as upload,
        ):
            generate_group_metadata(self.groups_file.name)
        self.assertEqual(generate.call_count, 2)
        upload.assert_not_called()

    def test_thumbnail_failure_stops_upload(self):
        self.write_groups({"group1": {"records": ["1 : 01:00"], "headlines": ["One"]}})
        self.create_video(1)
        with (
            patch("mks10_youtuber.ytOperator.generate_title_and_description",
                  return_value=("Title", "Description")) as generate,
            patch("mks10_youtuber.ytOperator.create_thumbnail",
                  side_effect=ValueError("Invalid image")),
            patch("mks10_youtuber.ytOperator.upload_group_video_details") as upload,
            self.assertRaisesRegex(ValueError, "Invalid image"),
        ):
            generate_group_metadata(self.groups_file.name)
        generate.assert_called_once()
        upload.assert_not_called()

    def test_upload_error_stops_before_next_group(self):
        self.write_groups({
            "group1": {"records": ["1 : 01:00"], "headlines": ["One"]},
            "group2": {"records": ["2 : 01:00"], "headlines": ["Two"]},
        })
        self.create_video(1)
        self.create_video(2)
        with patch("mks10_youtuber.ytOperator.generate_title_and_description",
                   return_value=("Title", "Description")):
            generate_group_metadata(self.groups_file.name)
        with (
            patch("mks10_youtuber.ytOperator.generate_title_and_description",
                  return_value=("Title", "Description")) as generate,
            patch("mks10_youtuber.youtube_upload.upload_single_video",
                  return_value={"success": False, "error": "quota exceeded"}) as upload,
            self.assertRaisesRegex(RuntimeError, "group1: quota exceeded"),
        ):
            upload_group_videos(self.groups_file.name)
        generate.assert_not_called()
        upload.assert_called_once()
        self.assertTrue((self.root / "Thumbnails_sample" / "Thumbnail_group1.png").is_file())
        self.assertTrue((self.root / "Thumbnails_sample" / "Thumbnail_group2.png").is_file())

    def test_missing_image_or_banner_fails_before_upload(self):
        self.write_groups({"group1": {"records": ["1 : 01:00"], "headlines": ["One"]}})
        self.create_video(1)
        image = self.root / "ImageGreet_sample" / "Image_Group1.png"
        image.unlink()
        with (
            patch("mks10_youtuber.ytOperator.generate_title_and_description") as generate,
            patch("mks10_youtuber.ytOperator.upload_group_video_details") as upload,
        ):
            with self.assertRaisesRegex(FileNotFoundError, "Greeting image for group1"):
                generate_group_metadata(self.groups_file.name)
            self.banner.unlink()
            with self.assertRaisesRegex(FileNotFoundError, "Thumbnail banner"):
                generate_group_metadata(self.groups_file.name)
        generate.assert_not_called()
        upload.assert_not_called()

    def test_success_without_url_reports_video_id(self):
        self.write_groups({"group1": {"records": ["1 : 01:00"], "headlines": ["One"]}})
        self.create_video(1)
        with patch("mks10_youtuber.ytOperator.generate_title_and_description",
                   return_value=("Title", "Description")):
            generate_group_metadata(self.groups_file.name)
        with (
            patch("mks10_youtuber.ytOperator.generate_title_and_description",
                  return_value=("Title", "Description")),
            patch("mks10_youtuber.youtube_upload.upload_single_video",
                  return_value={"success": True, "url": None, "video_id": "abc"}),
            self.assertRaisesRegex(RuntimeError, "video ID: abc"),
        ):
            upload_group_videos(self.groups_file.name)

    def test_thumbnail_upload_failure_reports_existing_video_and_stops(self):
        self.write_groups({
            "group1": {"records": ["1 : 01:00"], "headlines": ["One"]},
            "group2": {"records": ["2 : 01:00"], "headlines": ["Two"]},
        })
        self.create_video(1)
        self.create_video(2)
        with patch("mks10_youtuber.ytOperator.generate_title_and_description",
                   return_value=("Title", "Description")):
            generate_group_metadata(self.groups_file.name)
        with (
            patch("mks10_youtuber.ytOperator.generate_title_and_description",
                  return_value=("Title", "Description")) as generate,
            patch("mks10_youtuber.youtube_upload.upload_single_video",
                  return_value={"success": True, "url": "https://youtube.example/1",
                                "video_id": "video1", "thumbnail_uploaded": False,
                                "playlist_added": True}) as upload,
            self.assertRaisesRegex(RuntimeError, r"uploaded to https://youtube\.example/1.*thumbnail upload failed.*video1"),
        ):
            upload_group_videos(self.groups_file.name)
        generate.assert_not_called()
        upload.assert_called_once()
        self.assertEqual(
            json.loads((self.root / "UploadedVideos_sample.json").read_text(encoding="utf-8")),
            {"group1": {"title": "Title", "Video_ID": "video1",
                        "URL": "https://youtube.example/1", "Desription": "Description"},
             "group2": {"title": "Title", "Desription": "Description"}},
        )

    def test_successful_upload_is_saved_before_later_group_fails(self):
        self.write_groups({
            "group1": {"records": ["1 : 01:00"], "headlines": ["One"]},
            "group2": {"records": ["2 : 01:00"], "headlines": ["Two"]},
        })
        self.create_video(1)
        self.create_video(2)
        output = self.root / "UploadedVideos_sample.json"
        output.write_text(json.dumps({"group9": {"Video_ID": "old"}}), encoding="utf-8")
        with patch("mks10_youtuber.ytOperator.generate_title_and_description",
                   return_value=("News", "Résumé\n#news")):
            generate_group_metadata(self.groups_file.name)
        with (
            patch("mks10_youtuber.ytOperator.generate_title_and_description",
                  return_value=("News", "Résumé\n#news")),
            patch("mks10_youtuber.youtube_upload.upload_single_video", side_effect=[
                {"success": True, "url": "https://youtube.example/1", "video_id": "id1",
                 "thumbnail_uploaded": True, "playlist_added": True},
                {"success": False, "error": "quota exceeded"},
            ]),
            self.assertRaisesRegex(RuntimeError, "group2: quota exceeded"),
        ):
            upload_group_videos(self.groups_file.name)
        self.assertEqual(json.loads(output.read_text(encoding="utf-8")), {
            "group9": {"Video_ID": "old"},
            "group1": {"title": "News", "Video_ID": "id1",
                       "URL": "https://youtube.example/1", "Desription": "Résumé\n#news"},
            "group2": {"title": "News", "Desription": "Résumé\n#news"},
        })
        with patch("mks10_youtuber.ytOperator.upload_group_video_details",
                   return_value=UploadedVideo("id2", "https://youtube.example/2")) as upload:
            upload_group_videos(self.groups_file.name)
        self.assertEqual(upload.call_count, 1)
        self.assertEqual(upload.call_args.args[1], "group2")
        self.assertEqual(json.loads(output.read_text(encoding="utf-8"))["group1"]["Video_ID"], "id1")

    def test_invalid_existing_upload_file_stops_before_upload(self):
        self.write_groups({"group1": {"records": ["1 : 01:00"], "headlines": ["One"]}})
        output = self.root / "UploadedVideos_sample.json"
        output.write_text("[]", encoding="utf-8")
        with (
            patch("mks10_youtuber.ytOperator.generate_title_and_description") as generate,
            patch("mks10_youtuber.ytOperator.upload_group_video_details") as upload,
            self.assertRaisesRegex(ValueError, "must contain an object"),
        ):
            generate_group_metadata(self.groups_file.name)
        generate.assert_not_called()
        upload.assert_not_called()
        self.assertEqual(output.read_text(encoding="utf-8"), "[]")

    def test_upload_resumes_and_preserves_existing_metadata(self):
        self.write_groups({
            "group1": {"records": ["1 : 01:00"], "headlines": ["One"]},
            "group2": {"records": ["2 : 01:00"], "headlines": ["Two"]},
        })
        self.create_video(1)
        video2 = self.create_video(2)
        output = self.root / "UploadedVideos_sample.json"
        output.write_text(json.dumps({
            "group1": {"title": "First", "Desription": "First description",
                       "Video_ID": "id1", "URL": "https://youtube.example/1"},
            "group2": {"title": "Second", "Desription": "Second description"},
        }), encoding="utf-8")
        with (
            patch("mks10_youtuber.ytOperator.generate_title_and_description") as generate,
            patch("mks10_youtuber.ytOperator.upload_group_video_details",
                  return_value=UploadedVideo("id2", "https://youtube.example/2")) as upload,
        ):
            generate_group_metadata(self.groups_file.name)
            upload_group_videos(self.groups_file.name)
            upload_group_videos(self.groups_file.name)
        generate.assert_not_called()
        upload.assert_called_once_with(
            video2, "group2", "Second", "Second description",
            thumbnail_file=self.root / "Thumbnails_sample" / "Thumbnail_group2.png",
        )
        self.assertEqual(json.loads(output.read_text(encoding="utf-8"))["group2"], {
            "title": "Second", "Desription": "Second description",
            "Video_ID": "id2", "URL": "https://youtube.example/2",
        })

    def test_partial_upload_record_is_not_uploaded(self):
        self.write_groups({"group1": {"records": ["1 : 01:00"], "headlines": ["One"]}})
        output = self.root / "UploadedVideos_sample.json"
        for field in ("Video_ID", "URL"):
            with self.subTest(field=field):
                output.write_text(json.dumps({
                    "group1": {"title": "Title", "Desription": "Description", field: "existing"}
                }), encoding="utf-8")
                with (
                    patch("mks10_youtuber.ytOperator.upload_group_video_details") as upload,
                    self.assertRaisesRegex(ValueError, "Do not re-upload"),
                ):
                    upload_group_videos(self.groups_file.name)
                upload.assert_not_called()

    def test_upload_requires_metadata_for_every_group_before_uploading(self):
        self.write_groups({
            "group1": {"records": ["1 : 01:00"], "headlines": ["One"]},
            "group2": {"records": ["2 : 01:00"], "headlines": ["Two"]},
        })
        output = self.root / "UploadedVideos_sample.json"
        with self.assertRaisesRegex(FileNotFoundError, "metadata file not found"):
            upload_group_videos(self.groups_file.name)
        output.write_text(json.dumps({
            "group1": {"title": "Title", "Desription": "Description"}
        }), encoding="utf-8")
        with (
            patch("mks10_youtuber.ytOperator.upload_group_video_details") as upload,
            self.assertRaisesRegex(ValueError, "Metadata for group2 not found"),
        ):
            upload_group_videos(self.groups_file.name)
        upload.assert_not_called()

    def test_save_failure_reports_uploaded_video_and_preserves_existing_file(self):
        self.write_groups({"group1": {"records": ["1 : 01:00"], "headlines": ["One"]}})
        self.create_video(1)
        output = self.root / "UploadedVideos_sample.json"
        output.write_text('{"group9": {"Video_ID": "old"}}', encoding="utf-8")
        with patch("mks10_youtuber.ytOperator.generate_title_and_description",
                   return_value=("Title", "Description")):
            generate_group_metadata(self.groups_file.name)
        before_upload = output.read_text(encoding="utf-8")
        with (
            patch("mks10_youtuber.ytOperator.generate_title_and_description",
                  return_value=("Title", "Description")),
            patch("mks10_youtuber.youtube_upload.upload_single_video",
                  return_value={"success": True, "url": "https://youtube.example/1",
                                "video_id": "id1", "thumbnail_uploaded": True,
                                "playlist_added": True}),
            patch("mks10_youtuber.ytOperator.os.replace", side_effect=OSError("disk error")),
            self.assertRaisesRegex(RuntimeError, r"id1.*youtube\.example/1.*could not be saved"),
        ):
            upload_group_videos(self.groups_file.name)
        self.assertEqual(output.read_text(encoding="utf-8"), before_upload)
        self.assertEqual(list(self.root.glob("*.tmp")), [])

    def test_missing_thumbnail_fails_before_upload(self):
        video = self.create_video(1)
        with (
            patch("mks10_youtuber.youtube_upload.upload_single_video") as upload,
            self.assertRaisesRegex(FileNotFoundError, "Thumbnail for group1"),
        ):
            upload_group_video(video, "group1", "Title", "Description",
                               thumbnail_file=self.root / "missing.png")
        upload.assert_not_called()

    def test_playlist_add_failure_reports_existing_video(self):
        video = self.create_video(1)
        with (
            patch("mks10_youtuber.youtube_upload.upload_single_video",
                  return_value={"success": True, "url": "https://youtube.example/1",
                                "video_id": "video1", "playlist_added": False}),
            self.assertRaisesRegex(RuntimeError, r"youtube\.example/1.*playlist addition failed.*video1"),
        ):
            upload_group_video(video, "group1", "Title", "Description")

    def test_invalid_thumbnail_fails_before_upload(self):
        video = self.create_video(1)
        thumbnail = self.root / "thumbnail.gif"
        thumbnail.write_bytes(b"image")
        with patch("mks10_youtuber.youtube_upload.upload_single_video") as upload:
            with self.assertRaisesRegex(ValueError, "Unsupported thumbnail format"):
                upload_group_video(video, "group1", "Title", "Description",
                                   thumbnail_file=thumbnail)
            thumbnail = self.root / "large.png"
            with thumbnail.open("wb") as file:
                file.seek(50 * 1024 * 1024)
                file.write(b"\0")
            with self.assertRaisesRegex(ValueError, "larger than 50 MB"):
                upload_group_video(video, "group1", "Title", "Description",
                                   thumbnail_file=thumbnail)
        upload.assert_not_called()

    def test_reusable_upload_uses_existing_thumbnail_utility(self):
        video = self.create_video(1)
        thumbnail = self.root / "thumbnail.png"
        Image.new("RGB", (10, 10), "green").save(thumbnail)
        with (
            patch("util.youtubeUtil.upload_video.create_youtube_service") as service,
            patch("util.youtubeUtil.upload_video.find_playlist", return_value="playlist1") as find,
            patch("util.youtubeUtil.upload_video.upload_video",
                  return_value={"id": "video1", "url": "https://youtube.example/1"}) as upload,
            patch("util.youtubeUtil.upload_video.upload_thumbnail", return_value=True) as upload_thumbnail,
            patch("util.youtubeUtil.upload_video.add_video_to_playlist", return_value=True) as add,
        ):
            url = upload_group_video(video, "group1", "Title", "Description",
                                     thumbnail_file=thumbnail)
        self.assertEqual(url, "https://youtube.example/1")
        upload_thumbnail.assert_called_once_with(
            youtube=service.return_value, video_id="video1", thumbnail_file=str(thumbnail)
        )
        find.assert_called_once_with(service.return_value, "Daily News Updates")
        add.assert_called_once_with(youtube=service.return_value, playlist_id="playlist1", video_id="video1")
        self.assertFalse(upload.call_args.kwargs["self_declared_made_for_kids"])
        self.assertFalse(upload.call_args.kwargs["has_paid_product_placement"])
        self.assertTrue(upload.call_args.kwargs["contains_synthetic_media"])

    def test_playlist_lookup_failure_prevents_video_upload(self):
        video = self.create_video(1)
        with (
            patch("util.youtubeUtil.upload_video.create_youtube_service"),
            patch("util.youtubeUtil.upload_video.find_playlist", side_effect=RuntimeError("playlist error")),
            patch("util.youtubeUtil.upload_video.upload_video") as upload,
            self.assertRaisesRegex(RuntimeError, "playlist error"),
        ):
            upload_single_video(str(video), "Title", add_to_playlist=True)
        upload.assert_not_called()

    def test_missing_playlist_is_created_and_video_is_added(self):
        video = self.create_video(1)
        with (
            patch("util.youtubeUtil.upload_video.create_youtube_service") as service,
            patch("util.youtubeUtil.upload_video.find_playlist", return_value=None),
            patch("util.youtubeUtil.upload_video.create_playlist", return_value="new-playlist") as create,
            patch("util.youtubeUtil.upload_video.upload_video",
                  return_value={"id": "video1", "url": "https://youtube.example/1"}),
            patch("util.youtubeUtil.upload_video.add_video_to_playlist", return_value=True) as add,
        ):
            upload_group_video(video, "group1", "Title", "Description")
        self.assertEqual(create.call_args.args[1], "Daily News Updates")
        self.assertIn("MaithiliGlobalEnglishNews", create.call_args.args[2])
        add.assert_called_once_with(youtube=service.return_value, playlist_id="new-playlist", video_id="video1")

    def test_video_request_sets_declarations_and_preserves_omitted_defaults(self):
        video = self.create_video(1)
        youtube = Mock()
        request = youtube.videos.return_value.insert.return_value
        request.next_chunk.return_value = (None, {"id": "video1"})
        with (
            patch("util.youtubeUtil.upload_video.MediaFileUpload"),
            patch("builtins.print"),
        ):
            upload_video(youtube, str(video), "Title", self_declared_made_for_kids=False,
                         has_paid_product_placement=False, contains_synthetic_media=True)
            args = youtube.videos.return_value.insert.call_args.kwargs
            self.assertEqual(args["part"], "snippet,status,paidProductPlacementDetails")
            self.assertEqual(args["body"]["status"], {
                "privacyStatus": "private", "selfDeclaredMadeForKids": False,
                "containsSyntheticMedia": True,
            })
            self.assertEqual(args["body"]["paidProductPlacementDetails"], {
                "hasPaidProductPlacement": False
            })

            upload_video(youtube, str(video), "Title")
            args = youtube.videos.return_value.insert.call_args.kwargs
            self.assertEqual(args["part"], "snippet,status")
            self.assertEqual(args["body"]["status"], {"privacyStatus": "private"})
            self.assertNotIn("paidProductPlacementDetails", args["body"])

    def test_legacy_upload_uses_current_channel_branding(self):
        import Driver

        with (
            patch("Driver.JsonUtil.read_json_content", return_value={"1": {"headline": "Headline"}}),
            patch("Driver.generate_youtube_assets",
                  return_value={"title": "Title", "thumbnail_file": "thumb.png"}),
            patch("Driver.compress_png", return_value="thumb_compressed.png"),
            patch("Driver.upload_single_video", return_value={"url": "https://youtube.example/1"}) as upload,
            patch("builtins.print"),
        ):
            Driver.upload_video("video.mp4", {"audio_1.mp3": "1"}, "articles.json")
        description = upload.call_args.kwargs["description"]
        self.assertIn("Subscribe to MaithiliGlobalEnglishNews", description)
        self.assertIn("#MaithiliGlobalEnglishNews", description)
        self.assertNotIn("MksGlobalNews", description)
        self.assertIn("MaithiliGlobalEnglishNews", upload.call_args.kwargs["tags"])

    def test_reusable_upload_rejects_missing_file_before_authentication(self):
        with (
            patch("mks10_youtuber.youtube_upload.upload_single_video") as upload,
            self.assertRaisesRegex(FileNotFoundError, "group1"),
        ):
            upload_group_video(self.root / "missing.mp4", "group1", "Title", "Description")
        upload.assert_not_called()


if __name__ == "__main__":
    unittest.main()
