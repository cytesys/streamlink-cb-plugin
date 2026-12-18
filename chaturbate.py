"""
$description Chaturbate
$url chaturbate.com
$type live
$metadata author
"""

import re
import requests

from time import monotonic
from datetime import timedelta
from string import ascii_letters, digits
from random import choices as random_choices
from requests.adapters import BaseAdapter

from streamlink.exceptions import PluginError
from streamlink.plugin import Plugin, pluginmatcher, pluginargument
from streamlink.plugin.api import validate
from streamlink.stream.hls import HLSStream

class CBAdapter(BaseAdapter):
    def __init__(self):
        super().__init__()
        from curl_cffi import requests as curl_requests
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
        if stream:
            raise NotImplementedError("Stream functionality is not implemented")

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
        response.headers = requests.structures.CaseInsensitiveDict(curl_response.headers)
        response._content = curl_response.content
        response._content_consumed = True
        response.url = curl_response.url
        response.request = request
        response.reason = curl_response.reason
        response.encoding = requests.utils.get_encoding_from_headers(response.headers)
        response.elapsed = timedelta(seconds=monotonic() - start)
        return response

    def close(self):
        self._curl.close()

@pluginargument(
    "minimal-adapter",
    action="store_true",
    help="Use the custom minimal adapter",
)
@pluginargument(
    "no-adapter",
    action="store_true",
    help="Don't use any adapters",
)
@pluginmatcher(re.compile(r"https?://(\w+\.)?chaturbate\.com/(?P<username>\w+)"))
class Chaturbate(Plugin):
    _API_HLS_URL = "https://chaturbate.com/get_edge_hls_url_ajax/"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.get_option('no-adapter'):
            self.logger.info("Not using any adapters")
        else:
            if self.get_option('minimal-adapter'):
                self.logger.info("Using the minimal adapter")
                try:
                    self.session.http.mount("https://", CBAdapter())
                except ModuleNotFoundError:
                    self.logger.critical("You must install curl-cffi for this to work")
                    raise PluginError("curl-cffi is not installed")
            else:
                self.logger.info("Using the default adapter")
                try:
                    from curl_adapter import CurlCffiAdapter
                except ModuleNotFoundError:
                    self.logger.critical("You must install curl-adapter for this to work")
                    raise PluginError("curl-adapter is not installed")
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
