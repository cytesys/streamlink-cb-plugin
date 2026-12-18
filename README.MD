# Chaturbate plugin for Streamlink

This is a [Streamlink](https://streamlink.github.io/) plugin for accessing Chaturbate streams.

## Background
In December 2026 there were some policy changes in Chaturbate CDN servers, which requires the TLS fingerprint to match 
a known browser. Currently, these changes has been reverted, so no adapter is needed to fetch data right now (see
below), but the policy changes will probably be implemented permanently soon.

## Usage
The plugin has some extra options you can use:
 * `--chaturbate-no-adapter`
 * `--chaturbate-minimal-adapter`

Options can be stored in a `streamlink` [configuration file](https://streamlink.github.io/cli/config.html), so you won't
have to type them every time.

`--chaturbate-no-adapter` takes precedence over `--chaturbate-minimal-adapter`.

### Default mode (no extra options)
The default is to use [curl-adapter](https://github.com/el1s7/curl-adapter). It will impersonate the Google Chrome
browser. The python package `curl-adapter` is required for this to work:

```sh
pip install curl-adapter
```

Note that this will add some overhead to streamlink. Also, `curl-adapter` is not compatible with `urllib3`>2.8.0 yet, so
if you get errors saying `('CurlStreamResponse' object has no attribute '_has_decoded_content')`, you will have to
install `urllib3`==2.8.0:

```sh
pip install urllib3==2.8.0
```

### Minimal adapter (`--chaturbate-minimal-adapter`)
This will use my own minimal adapter to fetch HTTP data. It will also impersonate the Google Chrome browser, and it
doesn't really add any overhead to streamlink. Actually, I feel it's a bit faster than native `streamlink`. It uses
[curl-cffi](https://github.com/lexiforest/curl_cffi) directly. It is crude, but it works smoothly. Some `streamlink`
functionality *may* not work, but I have not found anything that breaks yet.

The python package `curl-cffi` is required for this to work. `curl-cffi` is installed automatically when installing
`curl-adapter`, but you can install `curl-cffi` separately if you don't want to install `curl-adapter`:

```sh
pip install curl-cffi
```

### No adapter (`--chaturbate-no-adapter`)
This will use `streamlink` natively, so no extra python packages are needed for this to work. Note that this will likely
fail with `HTTP 403` errors in the future.

## Installation
The plugin is installed by copying `chaturbate.py` to the `streamlink` sideloading location, as described
[here](https://streamlink.github.io/cli/plugin-sideloading.html).

Both `curl-adapter` and `curl-cffi` are optional, the plugin will work natively if `--chaturbate-no-adapter`
is used (see above).
