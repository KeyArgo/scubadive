# Reference: CLI

Generated from `scubadive.cli.build_parser()`.

`scubadive`: Clean-room Scubadive: computer-use agent with user-supplied models

## Global options

- `-h`, `--help`: show this help message and exit
- `--config`: config file (JSON or TOML)

## `scubadive platforms`

(no options)

## `scubadive models`

(no options)

## `scubadive parse`

- positional `text`
- `--width` <width>, type `float`
- `--height` <height>, type `float`
- `--strict` <strict> (default `False`)

## `scubadive exec`

- positional `text`
- `--platform` <platform>

## `scubadive run`

- positional `prompt`
- `--model` <model>
- `--platform` <platform>
- `--steps` <steps>, type `int` (default `1`)
- `--persist` <persist> (default `False`)
- `--verbose` <verbose> (default `False`)

## `scubadive prompt`

- `--width` <width>, type `float`
- `--height` <height>, type `float`

## `scubadive serve`

- `--host` <host>
- `--port` <port>, type `int`
- `--platform` <platform>
