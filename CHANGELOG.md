# Changelog

## [0.8.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.7.0...v0.8.0) (2026-12-24)


### Features

* **agent:** qwen-code run j-ec158e7ab1d1bf72 ([e56edaf](https://github.com/jpe-ansible/ansible-collection-observability/commit/e56edaf43e39d39911e1790bb7394c3fbd3cfe43))
* **cribl_stream:** send one readable message per Grafana notification ([#35](https://github.com/jpe-ansible/ansible-collection-observability/issues/35)) ([5f0d73e](https://github.com/jpe-ansible/ansible-collection-observability/commit/5f0d73ecdee71c8e63ac590eab24a12cb7775ba0))
* describe the arguments of node_exporter and cadvisor ([#42](https://github.com/jpe-ansible/ansible-collection-observability/issues/42)) ([e56edaf](https://github.com/jpe-ansible/ansible-collection-observability/commit/e56edaf43e39d39911e1790bb7394c3fbd3cfe43))
* describe the arguments of unpoller and wan_hop_discovery ([#41](https://github.com/jpe-ansible/ansible-collection-observability/issues/41)) ([cf15e18](https://github.com/jpe-ansible/ansible-collection-observability/commit/cf15e18d99d24699f3861869591603b4753e0895))


### Bug Fixes

* **ntfy_docker:** find an alert's ticket by its stored id ([#39](https://github.com/jpe-ansible/ansible-collection-observability/issues/39)) ([ad713f4](https://github.com/jpe-ansible/ansible-collection-observability/commit/ad713f4618cc1f0cfcf686cf04784ecdd9ec64fa))

## [0.7.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.6.0...v0.7.0) (2026-12-24)


### Features

* **cribl_stream:** record GitHub jobs that their time limit ended ([#32](https://github.com/jpe-ansible/ansible-collection-observability/issues/32)) ([048158c](https://github.com/jpe-ansible/ansible-collection-observability/commit/048158ce1e2140a7264fcf66ba20b98489ec49bd))

## [0.6.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.5.0...v0.6.0) (2026-12-24)


### Features

* **ntfy_docker:** add the message template for Terrakube ([#33](https://github.com/jpe-ansible/ansible-collection-observability/issues/33)) ([a6973cb](https://github.com/jpe-ansible/ansible-collection-observability/commit/a6973cb421064e25c049fa8f8e8a784aa1faf240))

## [0.5.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.4.0...v0.5.0) (2026-12-24)


### Features

* **grafana_stack:** add quiet hours for named critical alerts ([#29](https://github.com/jpe-ansible/ansible-collection-observability/issues/29)) ([bf08f46](https://github.com/jpe-ansible/ansible-collection-observability/commit/bf08f46e3d40b5b25bd45752e79279b2a7b1f36b))

## [0.4.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.3.0...v0.4.0) (2026-12-23)


### Features

* **status_stack:** add the status page role ([#26](https://github.com/jpe-ansible/ansible-collection-observability/issues/26)) ([e30ddef](https://github.com/jpe-ansible/ansible-collection-observability/commit/e30ddefa0b2f585b3938b0c46e04eb6599624c50))

## [0.3.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.2.0...v0.3.0) (2026-12-23)


### Features

* **agent:** qwen-code-local run j-ac855a680598ed3b ([1e1bcfb](https://github.com/jpe-ansible/ansible-collection-observability/commit/1e1bcfb68bcb516529e16a82dfc35ef38a97f699))
* **grafana_stack:** install the internet line alerts ([#24](https://github.com/jpe-ansible/ansible-collection-observability/issues/24)) ([87d9cbf](https://github.com/jpe-ansible/ansible-collection-observability/commit/87d9cbf4c4d7723d30ac2c418363cea5455d7f02))
* **ntfy_docker:** take over the role from ansible-proxmox-apps ([#22](https://github.com/jpe-ansible/ansible-collection-observability/issues/22)) ([1e1bcfb](https://github.com/jpe-ansible/ansible-collection-observability/commit/1e1bcfb68bcb516529e16a82dfc35ef38a97f699))


### Bug Fixes

* **cribl_stream:** count Hermes log lines under their new source tags ([#23](https://github.com/jpe-ansible/ansible-collection-observability/issues/23)) ([9d7d6ef](https://github.com/jpe-ansible/ansible-collection-observability/commit/9d7d6ef3a14f182e1422cdd833ac03e9a4658bdb))
* **cribl_stream:** send GitHub data for repositories of every size ([#19](https://github.com/jpe-ansible/ansible-collection-observability/issues/19)) ([2b449f5](https://github.com/jpe-ansible/ansible-collection-observability/commit/2b449f56f1a873c1a401443f1fbb6a7ea2286051))
* **cribl_stream:** use one lookup form in the attribute filters ([#20](https://github.com/jpe-ansible/ansible-collection-observability/issues/20)) ([dee9230](https://github.com/jpe-ansible/ansible-collection-observability/commit/dee923093c354deac7ccda35a9a73e72cca97506))

## [0.2.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.1.3...v0.2.0) (2026-12-23)


### Features

* **roles:** take over the current state of the shared roles ([#15](https://github.com/jpe-ansible/ansible-collection-observability/issues/15)) ([332d0d8](https://github.com/jpe-ansible/ansible-collection-observability/commit/332d0d81462d31caaafadf7e9bc548ed9097b0d0))

## [0.1.3](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.1.2...v0.1.3) (2026-12-23)


### Bug Fixes

* start timers after a slow boot as well ([#12](https://github.com/jpe-ansible/ansible-collection-observability/issues/12)) ([f0c4555](https://github.com/jpe-ansible/ansible-collection-observability/commit/f0c45557c12d0269b3410c2a4fbc4ebbb40ef98d))

## [0.1.2](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.1.1...v0.1.2) (2026-12-21)


### Bug Fixes

* **roles:** sync shared roles with the source ([#8](https://github.com/jpe-ansible/ansible-collection-observability/issues/8)) ([19846bb](https://github.com/jpe-ansible/ansible-collection-observability/commit/19846bbb09f1cc02e9d004ad60ac3f2889350b39))

## [0.1.1](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.1.0...v0.1.1) (2026-12-20)


### Bug Fixes

* **cribl_stream:** keep Claude delegation and history events on the Splunk leg ([#5](https://github.com/jpe-ansible/ansible-collection-observability/issues/5)) ([197fb96](https://github.com/jpe-ansible/ansible-collection-observability/commit/197fb963d86dc4e2004eede8891095ec14e75948))

## 0.1.0 (2026-12-19)


### Features

* import the observability roles ([#1](https://github.com/jpe-ansible/ansible-collection-observability/issues/1)) ([fdec169](https://github.com/jpe-ansible/ansible-collection-observability/commit/fdec169a3a1d128bcb0ffbb77961b4a9ad0e9ef0))

## Changelog
