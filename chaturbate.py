"""
$description Chaturbate
$url chaturbate.com
$type live
$metadata author
"""

import re
import requests

from io import BytesIO
from time import monotonic
from datetime import timedelta
from string import ascii_letters, digits
from random import choices as random_choices
from requests.adapters import BaseAdapter
from curl_cffi import requests as curl_requests

from streamlink.exceptions import PluginError
from streamlink.plugin import Plugin, pluginmatcher
from streamlink.plugin.api import validate
from streamlink.stream.hls import HLSStream

class CBAdapter(BaseAdapter):
    def __init__(self):
        super().__init__()
        self._curl = curl_requests.Session(impersonate="chrome")

    def send(
        self,
        request,
        stream=False,
        timeout=None,
        verify=True,
        cert=None,
        proxies=None,
    ):
        start = monotonic()
        try:
            curl_response = self._curl.request(
                method=request.method,
                url=request.url,
                headers=dict(request.headers),
                data=request.body,
                timeout=timeout,
                verify=verify,
                cert=cert,
                proxies=proxies,
                allow_redirects=False,
            )
        except Exception as exc:
            raise requests.exceptions.ConnectionError(exc, request=request) from exc

        response = requests.Response()
        response.status_code = curl_response.status_code
        response.headers = requests.structures.CaseInsensitiveDict(
            curl_response.headers
        )
        response._content = curl_response.content
        response._content_consumed = not stream
        response.url = curl_response.url
        response.request = request
        response.reason = getattr(curl_response, "reason", None)
        response.encoding = requests.utils.get_encoding_from_headers(response.headers)
        response.elapsed = timedelta(seconds=monotonic() - start)
        response.raw = BytesIO(curl_response.content)
        return response

    def close(self):
        pass

@pluginmatcher(re.compile(r"https?://(\w+\.)?chaturbate\.com/(?P<username>\w+)"))
class Chaturbate(Plugin):
    _API_HLS_URL = "https://chaturbate.com/get_edge_hls_url_ajax/"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if not isinstance(self.session.http.get_adapter("https://"), CBAdapter):
            self.session.http.mount("https://", CBAdapter())

        if self._get_cookie("csrftoken") in (None, ""):
            self.session.http.cookies.set(
                "csrftoken",
                "".join(random_choices(ascii_letters + digits, k=32,)),
                domain="chaturbate.com",
            )

        if self._get_cookie("agreeterms") in (None, ""):
            self.session.http.cookies.set("agreeterms", "1", domain="chaturbate.com")

    def _get_cookie(self, name: str) -> str | None:
        return self.session.http.cookies.get(name, domain="chaturbate.com")

    def _get_csrf_token(self) -> str:
        token = self._get_cookie("csrftoken")
        if token is None:
            raise PluginError("Could not get the CSRF token")
        return token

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
                "csrfmiddlewaretoken": (None, self._get_csrf_token()),
            },
            schema=validate.Schema(
                validate.parse_json(),
                {
                    "success": bool,
                    "url": str,
                    "room_status": str,
                    "hidden_message": str,
                }
            )
        )

        if not data['success']:
            raise PluginError("This room does not exist")

        self.logger.info("Stream status: %s", data['room_status'])

        if data['hidden_message']:
            self.logger.info("Hidden message: %s", data['hidden_message'])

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
