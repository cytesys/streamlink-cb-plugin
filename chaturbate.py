"""
$description Chaturbate
$url chaturbate.com
$type live
$metadata author
"""

import re

from string import ascii_letters, digits
from random import choices as random_choices
from curl_adapter import CurlCffiAdapter

from streamlink.exceptions import PluginError
from streamlink.plugin import Plugin, pluginmatcher
from streamlink.plugin.api import validate
from streamlink.stream.hls import HLSStream

@pluginmatcher(re.compile(r"https?://(\w+\.)?chaturbate\.com/(?P<username>\w+)"))
class Chaturbate(Plugin):
    _API_HLS_URL = "https://chaturbate.com/get_edge_hls_url_ajax/"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.session.http.mount("https://", CurlCffiAdapter())

        self._csrftoken = "".join(random_choices(ascii_letters + digits, k=32,))
        self.session.http.cookies.set(
            "csrftoken",
            self._csrftoken,
            domain="chaturbate.com",
        )

        self.session.http.cookies.set(
            "agreeterms",
            "1",
            domain="chaturbate.com"
        )

    def _get_streams(self):
        username = self.match.group("username").lower()

        data = self.session.http.post(
            self._API_HLS_URL,
            headers={
                "Origin": "https://chaturbate.com",
                "Referer": f"https://chaturbate.com/{username}/",
                "Sec-Fetch-Dest": "empty",
                "Sec-Fetch-Mode": "cors",
                "Sec-Fetch-Site": "same-origin",
                "Sec-GPC": "1",
                "X-Requested-With": "XMLHttpRequest",
            },
            allow_redirects=False,
            files={
                "room_slug": (None, username),
                "bandwidth": (None, "high"),
                "exclude_edge": (None, ""),
                "current_edge": (None, ""),
                "csrfmiddlewaretoken": (None, self._csrftoken),
            },
            schema=validate.Schema(
                validate.parse_json(),
                {
                    "success": bool,
                    "url": str,
                    "room_status": str,
                }
            )
        )

        if not data['success']:
            raise PluginError("This room does not exist")

        self.logger.info("Stream status: %s", data['room_status'])

        if not data['url']:
            return None

        self.author = username

        self.logger.debug("HLS playlist URL: %s", data['url'])

        headers = {
            "Origin": "https://chaturbate.com",
            "Referer": "https://chaturbate.com/",
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Site": "cross-site",
            "Sec-GPC": "1",
        }

        return HLSStream.parse_variant_playlist(self.session, data['url'], headers=headers)

__plugin__ = Chaturbate
