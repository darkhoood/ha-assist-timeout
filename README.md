# Assist Timeout

Raises Home Assistant's built-in **5 minute limit on Assist requests** for every
browser and every phone app at once, from the server side.

## Why

Home Assistant stops any Assist request that runs longer than 5 minutes and
shows **"Timeout running pipeline"**. On slow hardware a local model that
searches the web or writes a longer answer can need more time. The web frontend
and the Android companion app do not send a limit of their own, so Home
Assistant's default applies to all of them. This integration changes that
default, so nothing has to be set on any browser or phone.

## Install

### With HACS (like other custom integrations)

1. Put this folder structure in a GitHub repository (`custom_components/assist_timeout/`
   and `hacs.json` are already in the right places). Give the repository a short
   description (GitHub: *About*), HACS likes that.
2. HACS → ⋮ (top right) → **Custom repositories** → paste the repository URL →
   type **Integration** → **Add**.
3. Find **Assist Timeout** in HACS → **Download** → **restart Home Assistant**.

### By hand

Copy the folder `custom_components/assist_timeout` into the `custom_components`
folder of your Home Assistant configuration (next to `configuration.yaml`) and
restart Home Assistant.

## Set up

Settings → Devices & services → **Add integration** → **Assist Timeout** → tap a
limit (15 minutes is a good start). There is nothing to type.

To change it later: Settings → Devices & services → **Assist Timeout** →
**Configure**. The new limit applies at once, no restart.

## Check that it works

Developer tools → **Actions** → search for "Assist Timeout" and pick
**Show Assist time limit** → **Perform action**. For a 15 minute limit the
answer reads:

```yaml
limit_seconds: 900
limit_minutes: 15
home_assistant_default_seconds: 300
active: true
handler_check: ok
```

The log (Settings → System → Logs) also has the line
`Assist time limit set to 900 s`.

## What it does not change

- A single call from Home Assistant to the model server is still cut after about
  10 minutes without any answer data. That is the limit of Home Assistant's own
  model client, so going far above 15 to 20 minutes rarely helps.
- If a phone's screen turns off or the Assist window is closed during a long
  wait, the answer has nowhere to go. Keep the window open.
- A small local model server answers one question at a time. If two people ask
  together, the second question waits, and its clock is already running.

## If it says "Failed to set up"

A Home Assistant update changed the code this integration depends on. It checks
first and then refuses to change anything, and the log line (look for
`assist_timeout`) says so. Nothing else is affected and Home Assistant's own
5 minute limit stays in place. Look for an updated version of this integration.

## Remove

Delete the integration (or disable it). Home Assistant's own 5 minute limit
comes back immediately, no restart needed.

## How it works

Home Assistant's websocket command `assist_pipeline/run` uses

```python
timeout = msg.get("timeout", DEFAULT_PIPELINE_TIMEOUT)
```

in `homeassistant/components/assist_pipeline/websocket_api.py`, and neither the
web frontend nor the Android app passes a `timeout`. While loaded, this
integration sets `DEFAULT_PIPELINE_TIMEOUT` in that module to your chosen value
and puts the original back on unload. Before changing anything it checks that
the handler really reads that name (`handler_check` above). It does not patch
any other code and it does not touch your pipelines or agents.

## Status

Version 0.1.0, written against the source of Home Assistant 2026.12.1. It was
tested with stand-ins for Home Assistant (the real thing needs Python 3.14),
including the real Assist handler code taken from that release, but it has not
been run on a live Home Assistant yet. If something looks wrong, the log lines
that mention `assist_timeout` are the place to start.
