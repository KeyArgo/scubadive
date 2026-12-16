# Reference: CLI

Generated from `skydive.cli.build_parser()`.

`skydive` — Clean-room Skydive: computer-use agent with user-supplied models

## Global options

- `-h`, `--help` — show this help message and exit
- `--config` — config file (JSON or TOML)

## `skydive platforms`

(no options)

## `skydive models`

(no options)

## `skydive parse`

- positional `text`
- `--width` <width>, type `float`
- `--height` <height>, type `float`
- `--strict` <strict> (default `False`)

## `skydive exec`

- positional `text`
- `--platform` <platform>

## `skydive run`

- positional `prompt`
- `--model` <model>
- `--platform` <platform>
- `--steps` <steps>, type `int` (default `1`)
- `--persist` <persist> (default `False`)
- `--verbose` <verbose> (default `False`)

## `skydive prompt`

- `--width` <width>, type `float`
- `--height` <height>, type `float`

## `skydive serve`

- `--host` <host>
- `--port` <port>, type `int`
- `--platform` <platform>
