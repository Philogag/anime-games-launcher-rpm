# Local convenience wrapper. COPR itself uses .copr/Makefile.
#
#   make srpm    # generate anime-games-launcher.src.rpm into ./tmp
#
SPEC := $(CURDIR)/anime-games-launcher.spec

.PHONY: srpm

srpm:
	./scripts/srpm-make.sh "$(SPEC)" "$(CURDIR)/tmp"
