## Summary

```text
feat(windows)!: add GOES-19 dashboard and recovery
```

## Description

```text
Split the Windows wallpaper application into a source package with
separate NOAA, storage, scheduling, console and Win32 adapters.

Search the latest UTC slots, decode JPEGs in RAM and skip duplicate
content. Keep a temporary wallpaper and persist pending changes before
calling Windows so that interrupted updates can be recovered.

Add an interactive console, offline demo, dry run, one-shot execution
and TOML settings. Replace obsolete tests with isolated regression
and integration tests. Preserve the previous scripts under archive.

BREAKING CHANGE: remove legacy module-level helpers and batch downloads.
The root launcher remains available for direct execution.
```
