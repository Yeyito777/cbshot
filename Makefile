PREFIX ?= $(HOME)/.local
.PHONY: build install
build:
	cbang build .
install:
	PREFIX="$(PREFIX)" ./install.sh
