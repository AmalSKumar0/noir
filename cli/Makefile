.PHONY: all build install test clean

BINARY_NAME=noir
INSTALL_DIR=$(HOME)/.local/bin
LDFLAGS=-ldflags="-s -w"

all: test build

build:
	go build $(LDFLAGS) -o $(BINARY_NAME) main.go

install:
	mkdir -p $(INSTALL_DIR)
	go build $(LDFLAGS) -o $(INSTALL_DIR)/$(BINARY_NAME) main.go
	@echo "Installed noir binary to $(INSTALL_DIR)/$(BINARY_NAME)"

test:
	go test -v ./...

clean:
	rm -f $(BINARY_NAME)

.PHONY: downloads
downloads:
	@set -e; for target in linux/amd64 linux/arm64 darwin/amd64 darwin/arm64 windows/amd64; do \
		os=$${target%/*}; arch=$${target#*/}; name=noir-$$os-$$arch; \
		if [ "$$os" = windows ]; then name=$$name.exe; fi; \
		CGO_ENABLED=0 GOOS=$$os GOARCH=$$arch go build -trimpath $(LDFLAGS) -o "../frontend/public/downloads/$$name" .; \
	done
