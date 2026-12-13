from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from urllib.error import HTTPError

from pipelines import odpt


class ExtensionResourcesTest(TestCase):
    def test_expires_after_the_scheduled_distribution_date(self):
        with ThreadPoolExecutor(1) as pool, patch.object(odpt, "_extension_feed") as load:
            feeds = odpt._extension_feeds("2027-03-12", pool)
            self.assertEqual(len(feeds), 16)
            load.reset_mock()
            self.assertEqual(odpt._extension_feeds("2027-03-13", pool), [])
            load.assert_not_called()

    def test_license_and_format_are_checked_on_the_resource_page(self):
        resource_page = """
            <a class="resource-url-analytics" href="https://api-public.odpt.org/flex.zip">ZIP</a>
            <tr><th scope="row">データ形式</th><td>{format}</td></tr>
            <tr><th scope="row">ライセンス</th><td><a href="{license_url}" rel="dc:rights">ライセンス</a></td></tr>
        """
        cc_by = odpt.LICENSES["CC-BY-4.0"][1]
        cases = [
            ("GTFS-Flex", cc_by, None),
            ("GTFS/GTFS-JP", cc_by, "expected GTFS-Flex"),
            ("GTFS-Flex", "https://developer.odpt.org/challenge_license", "expected CC BY 4.0"),
        ]
        for file_format, license_url, error in cases:
            with self.subTest(file_format=file_format, license_url=license_url), patch.object(
                odpt, "_get", return_value=resource_page.format(format=file_format, license_url=license_url)
            ):
                if error:
                    with self.assertRaisesRegex(ValueError, error):
                        odpt._resource("example", "test-resource", expected_format="GTFS-Flex")
                else:
                    resource = odpt._resource("example", "test-resource", expected_format="GTFS-Flex")
                    self.assertEqual(resource["url"], "https://api-public.odpt.org/flex.zip")

    def test_flex_and_ordinary_resources_can_share_a_dataset(self):
        dataset = "miraishare_maebashi_demand"
        extension_id = odpt.FLEX_RESOURCES[dataset]
        ordinary = {
            "url": "https://api-public.odpt.org/timetable.zip",
            "resource_id": "ordinary",
            "issued_on": None,
        }
        extension = {
            "url": "https://api-public.odpt.org/flex.zip",
            "resource_id": extension_id,
            "resource_name": "Flex",
        }
        with patch.object(odpt, "_dataset_metadata", return_value=({}, [extension_id, "ordinary"])), patch.object(
            odpt, "_resource", side_effect=[ordinary, extension]
        ) as load:
            feed, = odpt._feeds_of(dataset, "CC-BY-4.0", "2027-03-12")
            load.assert_called_once_with(dataset, "ordinary")
            self.assertEqual(feed["feed_id"], dataset)
            self.assertEqual(odpt._extension_feed(dataset, extension_id, "GTFS-Flex")["feed_id"], f"{dataset}/flex")

    def test_unavailable_extension_does_not_fall_through_as_an_empty_feed(self):
        url = "https://api-public.odpt.org/flex.zip"
        with patch.object(odpt, "fetch_file", side_effect=HTTPError(url, 404, "Not Found", {}, None)):
            with self.assertRaisesRegex(RuntimeError, "cannot fetch the declared resource"):
                odpt._download({"feed_id": "example/flex", "format": "GTFS-Flex", "url": url, "expected_format": "GTFS-Flex"}, Path("unused"))
