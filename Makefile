.PHONY: build pre-release release

IMAGE := localhost/airbaltic-da62-builder
VERSION ?= local
export ARCHIVE := output/airBaltic-ES-DAZ-$(VERSION).zip

build:
	@mkdir -p output
	podman build --tag $(IMAGE) scripts
	podman run --rm --network=none --env ARCHIVE \
		--volume "$$PWD/src:/work/src:ro,Z" \
		--volume "$$PWD/resources:/work/resources:ro,Z" \
		--volume "$$PWD/output:/work/output:Z" \
		$(IMAGE)
	@test -s "$$ARCHIVE"

pre-release:
	git tag --sort=authordate | tail -n 1

release:
	@test -n "$$tag" || { echo "Usage: make release tag=v1.2.3" >&2; exit 1; }
	git tag "$$tag" && git push origin "$$tag"

