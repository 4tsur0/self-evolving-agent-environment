#!/bin/sh
# Run once with an external scratch path. Never build or import the checkout.
set -eu
dest=${1:?scratch directory}/click
if [ ! -d "$dest" ]; then
    git clone --no-checkout --depth 1 --branch 8.1.8 https://github.com/pallets/click.git "$dest"
fi
test "$(git -C "$dest" rev-parse HEAD)" = 934813e4d421071a1b3db3973c02fe2721359a6e
