# Chaturbate plugin for Streamlink

This is a [Streamlink](https://streamlink.github.io/) plugin for accessing Chaturbate streams.

The plugin uses [curl-adapter](https://github.com/el1s7/curl-adapter) for HTTP requests. Streamlink and
`curl-adapter` must both be installed.

## Installation
Install `curl-adapter`:
```sh
pip install curl-adapter
```
The plugin itself is installed by copying `chaturbate.py` to the streamlink sideloading location, as described
[here](https://streamlink.github.io/cli/plugin-sideloading.html).

## Important
`curl-adapter` is apparently not compatible with `urllib3`>2.8.0 (yet). If you get errors when using
this plugin, install `urllib3`==v2.8.0:
```sh
pip install urllib3==2.8.0
```
