PREFIX ?= $(HOME)/.local
.PHONY: build install
build:
	cbang build .
install: build
	mkdir -p "$(PREFIX)/bin"
	ln -sfn "$(CURDIR)/cbshot" "$(PREFIX)/bin/cbshot"
