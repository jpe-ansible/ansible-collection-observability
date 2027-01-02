# Changelog

## [0.48.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.47.4...v0.48.0) (2027-01-02)


### Features

* **status_stack:** add a push endpoint that proves the live token ([#323](https://github.com/jpe-ansible/ansible-collection-observability/issues/323)) ([7db7da4](https://github.com/jpe-ansible/ansible-collection-observability/commit/7db7da4df456c29c2df918e97e817c5cec093c00))

## [0.47.4](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.47.3...v0.47.4) (2027-01-02)


### Bug Fixes

* **prometheus_stack:** probe only what the git mirror serves ([#320](https://github.com/jpe-ansible/ansible-collection-observability/issues/320)) ([2e465ea](https://github.com/jpe-ansible/ansible-collection-observability/commit/2e465ea8a00824ef0fc5a3b932d0c0455f16e88e))

## [0.47.3](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.47.2...v0.47.3) (2027-01-02)


### Bug Fixes

* **clickhouse_docker:** let the first check run with the collector pass ([#317](https://github.com/jpe-ansible/ansible-collection-observability/issues/317)) ([b75eaee](https://github.com/jpe-ansible/ansible-collection-observability/commit/b75eaeeb68bcfcbddf26bb8c446adb3cf8989c07))

## [0.47.2](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.47.1...v0.47.2) (2027-01-02)


### Performance

* **phoenix:** check the dump file without reading it ([#311](https://github.com/jpe-ansible/ansible-collection-observability/issues/311)) ([f12cb7b](https://github.com/jpe-ansible/ansible-collection-observability/commit/f12cb7bc22a3ff65ef0ae4d4066a21fe73158fab))

## [0.47.1](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.47.0...v0.47.1) (2027-01-02)


### Bug Fixes

* **pve_node_exporter:** preview a new release in check mode ([#313](https://github.com/jpe-ansible/ansible-collection-observability/issues/313)) ([6b31f2a](https://github.com/jpe-ansible/ansible-collection-observability/commit/6b31f2a4d7f459bfe280440703698c91df768d6e))
* read the package index once per hour in install steps ([#309](https://github.com/jpe-ansible/ansible-collection-observability/issues/309)) ([2298b1b](https://github.com/jpe-ansible/ansible-collection-observability/commit/2298b1bb9a8d1829281d4c53f2fef06ccafcde1f))
* **syslog_forwarder:** keep watched files out of the local syslog ([#310](https://github.com/jpe-ansible/ansible-collection-observability/issues/310)) ([9b443d5](https://github.com/jpe-ansible/ansible-collection-observability/commit/9b443d51b202f19b1f42bd30917e342f7e114bc0))

## [0.47.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.46.0...v0.47.0) (2027-01-02)


### Features

* **pbs_exporter:** trust a server by its certificate fingerprint ([#306](https://github.com/jpe-ansible/ansible-collection-observability/issues/306)) ([0fd6fba](https://github.com/jpe-ansible/ansible-collection-observability/commit/0fd6fba0441ec58aa971296f6efc9f0f34e089c0))


### Bug Fixes

* end async steps as soon as their work is done ([#305](https://github.com/jpe-ansible/ansible-collection-observability/issues/305)) ([a948e1c](https://github.com/jpe-ansible/ansible-collection-observability/commit/a948e1c786985b89c4f5902ecb226d926eebd7f9))
* **phoenix_docker:** leave the database directory to the PostgreSQL image ([#304](https://github.com/jpe-ansible/ansible-collection-observability/issues/304)) ([387cb87](https://github.com/jpe-ansible/ansible-collection-observability/commit/387cb873f195462ffca6f5e2527c6d1eba714bc0))

## [0.46.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.45.0...v0.46.0) (2027-01-02)


### Features

* **pbs_exporter:** add a role for the backup server exporter ([#297](https://github.com/jpe-ansible/ansible-collection-observability/issues/297)) ([c6e5e5d](https://github.com/jpe-ansible/ansible-collection-observability/commit/c6e5e5d8a321f40312cc76d5fa67eeb0b7f298de))

## [0.45.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.44.0...v0.45.0) (2027-01-02)


### Features

* **cribl_stream:** post one Slack line for each task event ([#299](https://github.com/jpe-ansible/ansible-collection-observability/issues/299)) ([e53e267](https://github.com/jpe-ansible/ansible-collection-observability/commit/e53e2670296e97399f1adb08c70e52377130ef63))

## [0.44.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.43.0...v0.44.0) (2027-01-02)


### Features

* **pve_textfile_collectors:** export the state of each pool device ([#295](https://github.com/jpe-ansible/ansible-collection-observability/issues/295)) ([b2c68ca](https://github.com/jpe-ansible/ansible-collection-observability/commit/b2c68ca2d0038aa38d677e234e8773c55092e9f2))

## [0.43.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.42.0...v0.43.0) (2027-01-01)


### Features

* **node_exporter:** count the systemd units in each state ([#291](https://github.com/jpe-ansible/ansible-collection-observability/issues/291)) ([2eb9104](https://github.com/jpe-ansible/ansible-collection-observability/commit/2eb9104d505a124d31be11e0dc3efdec61a4a71b))

## [0.42.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.41.1...v0.42.0) (2027-01-01)


### Features

* **cribl_stream:** index OTLP metrics of non-LLM services apart from LLM metrics ([#288](https://github.com/jpe-ansible/ansible-collection-observability/issues/288)) ([8aa09b1](https://github.com/jpe-ansible/ansible-collection-observability/commit/8aa09b1da5ae017dfb5abd74ac89ab87827a66f9))

## [0.41.1](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.41.0...v0.41.1) (2026-12-31)


### Bug Fixes

* **cribl_stream:** send Langfuse one trace update per new set of values ([#210](https://github.com/jpe-ansible/ansible-collection-observability/issues/210)) ([8f504f9](https://github.com/jpe-ansible/ansible-collection-observability/commit/8f504f9b7a1fcf38a033fd4af522d9aa724b5876))

## [0.41.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.40.0...v0.41.0) (2026-12-31)


### Features

* **cribl_stream:** record finished and timed-out Hermes runs ([#280](https://github.com/jpe-ansible/ansible-collection-observability/issues/280)) ([2619790](https://github.com/jpe-ansible/ansible-collection-observability/commit/2619790996b22a3a7d89af9a8fc3a1577fad7f66))

## [0.40.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.39.0...v0.40.0) (2026-12-31)


### Features

* **node_exporter:** report pending package upgrades of guests ([#262](https://github.com/jpe-ansible/ansible-collection-observability/issues/262)) ([8ab7fbb](https://github.com/jpe-ansible/ansible-collection-observability/commit/8ab7fbbbda73ff656ce4d7f5672fa3d5e889c7c5))

## [0.39.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.38.0...v0.39.0) (2026-12-31)


### Features

* **cribl_stream:** add an encrypted archive of all traces in the cheapest storage class ([#214](https://github.com/jpe-ansible/ansible-collection-observability/issues/214)) ([1acffa0](https://github.com/jpe-ansible/ansible-collection-observability/commit/1acffa026a3197b0c2c94f71e9342ca47572ca61))


### Bug Fixes

* **cribl_stream:** keep every poll of the Mac metrics ([#272](https://github.com/jpe-ansible/ansible-collection-observability/issues/272)) ([df7ca8f](https://github.com/jpe-ansible/ansible-collection-observability/commit/df7ca8ffafa9a29cd4d556139c937d25fe350e54))
* **langfuse_docker:** give Redis its password by a protected configuration file ([#233](https://github.com/jpe-ansible/ansible-collection-observability/issues/233)) ([22e4659](https://github.com/jpe-ansible/ansible-collection-observability/commit/22e46593d8730c4eaa7cd1a72daa33b1888dd740))

## [0.38.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.37.0...v0.38.0) (2026-12-31)


### Features

* **langfuse_docker:** report the length of the ingestion queues ([#230](https://github.com/jpe-ansible/ansible-collection-observability/issues/230)) ([818fe32](https://github.com/jpe-ansible/ansible-collection-observability/commit/818fe325c4129c7d3ac8f7f2f87857ae610ed102))

## [0.37.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.36.3...v0.37.0) (2026-12-31)


### Features

* **grafana_stack:** alert on a failed Mac deployment ([#264](https://github.com/jpe-ansible/ansible-collection-observability/issues/264)) ([7616fb3](https://github.com/jpe-ansible/ansible-collection-observability/commit/7616fb3623431871dda524d18b6957905d38f977))

## [0.36.3](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.36.2...v0.36.3) (2026-12-31)


### Bug Fixes

* **cadvisor:** let a check run pass before the first install ([#267](https://github.com/jpe-ansible/ansible-collection-observability/issues/267)) ([44411ba](https://github.com/jpe-ansible/ansible-collection-observability/commit/44411bac590e3731c56824fb1a24f7d036440182))

## [0.36.2](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.36.1...v0.36.2) (2026-12-31)


### Bug Fixes

* **cribl_stream:** name the run in the job duration metric ([#263](https://github.com/jpe-ansible/ansible-collection-observability/issues/263)) ([519899d](https://github.com/jpe-ansible/ansible-collection-observability/commit/519899ddd5338e28b0bdcc5274224c213fd83d9e))

## [0.36.1](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.36.0...v0.36.1) (2026-12-31)


### Bug Fixes

* **cribl_stream:** give the secret-age report its own sourcetype ([#255](https://github.com/jpe-ansible/ansible-collection-observability/issues/255)) ([df4c598](https://github.com/jpe-ansible/ansible-collection-observability/commit/df4c5989ea5987bc6fd0302b27b2fd537a6c2a91))

## [0.36.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.35.3...v0.36.0) (2026-12-30)


### Features

* **grafana_stack:** alert on subscription use per account ([#254](https://github.com/jpe-ansible/ansible-collection-observability/issues/254)) ([d315cf8](https://github.com/jpe-ansible/ansible-collection-observability/commit/d315cf842bd39256a5434c5d7d254703fe85a8dd))

## [0.35.3](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.35.2...v0.35.3) (2026-12-30)


### Bug Fixes

* **pve_syslog_forwarder:** read recent task logs without a pause ([#251](https://github.com/jpe-ansible/ansible-collection-observability/issues/251)) ([9fec1fe](https://github.com/jpe-ansible/ansible-collection-observability/commit/9fec1fe7512720603665bf136bbdf72ded4e5844))

## [0.35.2](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.35.1...v0.35.2) (2026-12-30)


### Bug Fixes

* **clickhouse:** read a stopped server's version before an upgrade ([#247](https://github.com/jpe-ansible/ansible-collection-observability/issues/247)) ([9ae47b2](https://github.com/jpe-ansible/ansible-collection-observability/commit/9ae47b2c244e44a2e261a408e60a117ebc1043e9))

## [0.35.1](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.35.0...v0.35.1) (2026-12-29)


### Bug Fixes

* **grafana_stack:** count an agent week as reset only near zero ([#242](https://github.com/jpe-ansible/ansible-collection-observability/issues/242)) ([b8d098d](https://github.com/jpe-ansible/ansible-collection-observability/commit/b8d098daa1208197bca958a0a95f1a197196d587))

## [0.35.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.34.0...v0.35.0) (2026-12-29)


### Features

* **alerts:** send fewer messages below critical ([#239](https://github.com/jpe-ansible/ansible-collection-observability/issues/239)) ([c2375f8](https://github.com/jpe-ansible/ansible-collection-observability/commit/c2375f8d6ec9b44e0a8a2e02a6c0c49ea4a000e1))

## [0.34.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.33.7...v0.34.0) (2026-12-29)


### Features

* **cribl_stream:** add authkey values to the redaction rules ([#235](https://github.com/jpe-ansible/ansible-collection-observability/issues/235)) ([da5d6d1](https://github.com/jpe-ansible/ansible-collection-observability/commit/da5d6d16c16fc70044a5238d5a5ec29625f3d289))
* **grafana_stack:** give every alert rule one of three levels ([#193](https://github.com/jpe-ansible/ansible-collection-observability/issues/193)) ([8f8071a](https://github.com/jpe-ansible/ansible-collection-observability/commit/8f8071af5b737f5173bab6574eb5febcaded0eb5))


### Bug Fixes

* **clickhouse_docker:** pass the client's passwords by environment and input ([#232](https://github.com/jpe-ansible/ansible-collection-observability/issues/232)) ([db3c98b](https://github.com/jpe-ansible/ansible-collection-observability/commit/db3c98b82e9920224487fdc2257bdc0eceeebf1d))
* **netmon:** give Telegraf its collector token by the environment ([#234](https://github.com/jpe-ansible/ansible-collection-observability/issues/234)) ([2e050f7](https://github.com/jpe-ansible/ansible-collection-observability/commit/2e050f7057c6516fcdfd9db411c3dc39e693a994))
* **observability:** keep files with credentials readable by their owner only ([#231](https://github.com/jpe-ansible/ansible-collection-observability/issues/231)) ([1a1bb65](https://github.com/jpe-ansible/ansible-collection-observability/commit/1a1bb6573fb7a0bab6710cd3cbda327f206bc9f0))

## [0.33.7](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.33.6...v0.33.7) (2026-12-29)


### Bug Fixes

* **cribl_stream:** verify the OpenBao package against its published checksum ([#225](https://github.com/jpe-ansible/ansible-collection-observability/issues/225)) ([20cae09](https://github.com/jpe-ansible/ansible-collection-observability/commit/20cae096fd18e595db8f30ce39ebe8add95470c8))

## [0.33.6](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.33.5...v0.33.6) (2026-12-29)


### Bug Fixes

* report an unreadable status as unknown ([#224](https://github.com/jpe-ansible/ansible-collection-observability/issues/224)) ([869480a](https://github.com/jpe-ansible/ansible-collection-observability/commit/869480ad43e2957639e86ca662ccc39b7078f86c))

## [0.33.5](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.33.4...v0.33.5) (2026-12-29)


### Bug Fixes

* **galaxy:** ship only the files of the collection ([#221](https://github.com/jpe-ansible/ansible-collection-observability/issues/221)) ([94e376e](https://github.com/jpe-ansible/ansible-collection-observability/commit/94e376e813a051fc9c5fd2a78e0c7da7db4916b7))

## [0.33.4](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.33.3...v0.33.4) (2026-12-29)


### Bug Fixes

* **ntfy_unit_failure:** accept service names with and without the suffix ([#217](https://github.com/jpe-ansible/ansible-collection-observability/issues/217)) ([faa0a93](https://github.com/jpe-ansible/ansible-collection-observability/commit/faa0a935121e58e19c0f42df034aec47e688ced8))

## [0.33.3](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.33.2...v0.33.3) (2026-12-28)


### Bug Fixes

* **grafana_stack:** deploy dashboards 1.74.1 ([#211](https://github.com/jpe-ansible/ansible-collection-observability/issues/211)) ([b7e6e67](https://github.com/jpe-ansible/ansible-collection-observability/commit/b7e6e672f4d601312ac321728ce61ef5efa6e25f))

## [0.33.2](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.33.1...v0.33.2) (2026-12-28)


### Bug Fixes

* **cribl_stream:** write lookup tables where Cribl reads them ([#207](https://github.com/jpe-ansible/ansible-collection-observability/issues/207)) ([c28c55d](https://github.com/jpe-ansible/ansible-collection-observability/commit/c28c55dd38f47d918ecbba7d8c3298876cb118b1))

## [0.33.1](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.33.0...v0.33.1) (2026-12-28)


### Performance

* **langfuse_docker:** declare the measured worker queue settings ([#204](https://github.com/jpe-ansible/ansible-collection-observability/issues/204)) ([8d2f57c](https://github.com/jpe-ansible/ansible-collection-observability/commit/8d2f57ce1bf610f577725a94e05f4593a9ee4f8d))

## [0.33.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.32.1...v0.33.0) (2026-12-28)


### Features

* **langfuse:** give Docker the time that Redis needs to save on a stop ([#201](https://github.com/jpe-ansible/ansible-collection-observability/issues/201)) ([a43e76e](https://github.com/jpe-ansible/ansible-collection-observability/commit/a43e76e048b06aae30a2e5aca8d318f194d48693))

## [0.32.1](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.32.0...v0.32.1) (2026-12-28)


### Bug Fixes

* **cribl_stream:** use the lookup and eval shape that Cribl loads ([#197](https://github.com/jpe-ansible/ansible-collection-observability/issues/197)) ([77094f3](https://github.com/jpe-ansible/ansible-collection-observability/commit/77094f3800ebcc011f277e2ee7c939377715d86b))

## [0.32.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.31.1...v0.32.0) (2026-12-28)


### Features

* **grafana_stack:** accept mounted disks for metrics and Grafana data ([#192](https://github.com/jpe-ansible/ansible-collection-observability/issues/192)) ([41c05b7](https://github.com/jpe-ansible/ansible-collection-observability/commit/41c05b7b9e86defafe782a552bacccdefaa0406a))

## [0.31.1](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.31.0...v0.31.1) (2026-12-28)


### Bug Fixes

* **cribl_stream:** keep plumbing spans out of Langfuse ([#188](https://github.com/jpe-ansible/ansible-collection-observability/issues/188)) ([c502da7](https://github.com/jpe-ansible/ansible-collection-observability/commit/c502da7f4f1666cfa9a973532e5b213c74803b3f))


### Performance

* **langfuse_docker:** run two workers with fewer OTel slots ([#189](https://github.com/jpe-ansible/ansible-collection-observability/issues/189)) ([0f041d2](https://github.com/jpe-ansible/ansible-collection-observability/commit/0f041d2fd99deac4b4bdd8b301505f5df6c5b7ed))

## [0.31.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.30.1...v0.31.0) (2026-12-28)


### Features

* **clickhouse_docker:** add a read-only user for agent sessions ([#185](https://github.com/jpe-ansible/ansible-collection-observability/issues/185)) ([0acb332](https://github.com/jpe-ansible/ansible-collection-observability/commit/0acb332049ab71df399ad567e9079b87d812a435))


### Bug Fixes

* **grafana_stack:** evaluate the router fallback alert again ([#184](https://github.com/jpe-ansible/ansible-collection-observability/issues/184)) ([2e3898c](https://github.com/jpe-ansible/ansible-collection-observability/commit/2e3898c3248b80b715746e80d8870ef96a315ee8))
* **renovate:** track every version pin ([#183](https://github.com/jpe-ansible/ansible-collection-observability/issues/183)) ([c3ef717](https://github.com/jpe-ansible/ansible-collection-observability/commit/c3ef71797c94802b32eef206f6313b5aa88a988d))

## [0.30.1](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.30.0...v0.30.1) (2026-12-28)


### Bug Fixes

* **grafana_stack:** keep the compose render out of the run log ([#180](https://github.com/jpe-ansible/ansible-collection-observability/issues/180)) ([b37f6f1](https://github.com/jpe-ansible/ansible-collection-observability/commit/b37f6f1428710f732516eb13c49a8d3f47cedd6a))

## [0.30.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.29.1...v0.30.0) (2026-12-27)


### Features

* **cribl_stream:** send every alert through the notification hub ([#177](https://github.com/jpe-ansible/ansible-collection-observability/issues/177)) ([6fbac6b](https://github.com/jpe-ansible/ansible-collection-observability/commit/6fbac6b0e475057a98042a5afbe7b43bc32fa4c5))

## [0.29.1](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.29.0...v0.29.1) (2026-12-27)


### Bug Fixes

* **ntfy_docker:** give every alert area a ticket group ([#173](https://github.com/jpe-ansible/ansible-collection-observability/issues/173)) ([f232fa1](https://github.com/jpe-ansible/ansible-collection-observability/commit/f232fa1a0ef97cc30613f64d0ca918e9ad5e52b5))

## [0.29.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.28.0...v0.29.0) (2026-12-27)


### Features

* **cribl_stream:** accept a second shared HEC token ([#169](https://github.com/jpe-ansible/ansible-collection-observability/issues/169)) ([af7c1d6](https://github.com/jpe-ansible/ansible-collection-observability/commit/af7c1d6e1f379e61271ca86336b55d887df4f74c))


### Bug Fixes

* **ntfy_docker:** keep up to 900 characters of a message in Slack ([#172](https://github.com/jpe-ansible/ansible-collection-observability/issues/172)) ([12d193b](https://github.com/jpe-ansible/ansible-collection-observability/commit/12d193bc85df324f9c053bf660a47b90042edefd))

## [0.28.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.27.2...v0.28.0) (2026-12-27)


### Features

* **cribl_stream:** start pull request runs from GitHub events ([#162](https://github.com/jpe-ansible/ansible-collection-observability/issues/162)) ([9d7272c](https://github.com/jpe-ansible/ansible-collection-observability/commit/9d7272c860abcac9174b7d8e493b9ddec724b4b7))
* **ntfy_docker:** route alerts by three levels ([#167](https://github.com/jpe-ansible/ansible-collection-observability/issues/167)) ([f9b339f](https://github.com/jpe-ansible/ansible-collection-observability/commit/f9b339fd59fb80024f883468351756e7c7fa7916))

## [0.27.2](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.27.1...v0.27.2) (2026-12-27)


### Bug Fixes

* **renovate:** track the dashboards release and ntfy-to-slack ([#163](https://github.com/jpe-ansible/ansible-collection-observability/issues/163)) ([e34789d](https://github.com/jpe-ansible/ansible-collection-observability/commit/e34789d74ccb432d7af582a6bc5c32694bd75a72))

## [0.27.1](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.27.0...v0.27.1) (2026-12-27)


### Bug Fixes

* **grafana_stack:** deploy grafana-dashboards v1.74.0 ([#159](https://github.com/jpe-ansible/ansible-collection-observability/issues/159)) ([7c88c8b](https://github.com/jpe-ansible/ansible-collection-observability/commit/7c88c8b028935250728543296f6a47f05360c3ac))

## [0.27.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.26.1...v0.27.0) (2026-12-27)


### Features

* **grafana_stack:** alert on agent weeks that reset or end unused ([#157](https://github.com/jpe-ansible/ansible-collection-observability/issues/157)) ([e9df9a2](https://github.com/jpe-ansible/ansible-collection-observability/commit/e9df9a2ad1f0695ea75fe5d14ef7e072e3fdc3fb))

## [0.26.1](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.26.0...v0.26.1) (2026-12-27)


### Bug Fixes

* **node_exporter:** check the listen address when the role runs ([#154](https://github.com/jpe-ansible/ansible-collection-observability/issues/154)) ([070a0e4](https://github.com/jpe-ansible/ansible-collection-observability/commit/070a0e42634a0e9c8fbfa8b56793385190a76559))

## [0.26.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.25.0...v0.26.0) (2026-12-27)


### Features

* **cribl:** name the job in the job duration metric ([#151](https://github.com/jpe-ansible/ansible-collection-observability/issues/151)) ([d6011bb](https://github.com/jpe-ansible/ansible-collection-observability/commit/d6011bb611238f5edb724d2d608cd1241952dfb4))

## [0.25.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.24.1...v0.25.0) (2026-12-27)


### Features

* add host monitoring roles for hypervisors ([#147](https://github.com/jpe-ansible/ansible-collection-observability/issues/147)) ([f4ecd2d](https://github.com/jpe-ansible/ansible-collection-observability/commit/f4ecd2d7c963097f164151793fbd1f8a989fe19b))

## [0.24.1](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.24.0...v0.24.1) (2026-12-27)


### Bug Fixes

* **cribl_stream:** collect the jobs of every recent commit ([#144](https://github.com/jpe-ansible/ansible-collection-observability/issues/144)) ([29b38c5](https://github.com/jpe-ansible/ansible-collection-observability/commit/29b38c56e42d7464fc7a41ddb315075448af4842))

## [0.24.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.23.0...v0.24.0) (2026-12-27)


### Features

* **langfuse_docker:** add Langfuse with configurable ingestion and evaluation ([#133](https://github.com/jpe-ansible/ansible-collection-observability/issues/133)) ([9961af2](https://github.com/jpe-ansible/ansible-collection-observability/commit/9961af23b65428993221aa1c5b506d5f53efe514))

## [0.23.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.22.2...v0.23.0) (2026-12-27)


### Features

* **clickhouse_docker:** add ClickHouse with optional trace metrics ([#132](https://github.com/jpe-ansible/ansible-collection-observability/issues/132)) ([8c77da4](https://github.com/jpe-ansible/ansible-collection-observability/commit/8c77da4fef7b9039accbc6bd0e04182f5890cbdb))
* **phoenix_docker:** add Phoenix with checked database readiness ([#96](https://github.com/jpe-ansible/ansible-collection-observability/issues/96)) ([0af1133](https://github.com/jpe-ansible/ansible-collection-observability/commit/0af11334fd38a90b00afae19f70b66ff592d29ec))


### Performance

* **ci:** reuse verified checks on identical content ([#137](https://github.com/jpe-ansible/ansible-collection-observability/issues/137)) ([d3eceef](https://github.com/jpe-ansible/ansible-collection-observability/commit/d3eceef5e94b7965bf0f33b46bc2e932040e32f2))

## [0.22.2](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.22.1...v0.22.2) (2026-12-27)


### Performance

* **cribl_stream:** write all pipelines in one step ([#129](https://github.com/jpe-ansible/ansible-collection-observability/issues/129)) ([611d6e7](https://github.com/jpe-ansible/ansible-collection-observability/commit/611d6e74cf6df0917d6ffb782c8d6dafa15ed424))

## [0.22.1](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.22.0...v0.22.1) (2026-12-27)


### Bug Fixes

* **cribl_stream:** count every workflow job once ([#126](https://github.com/jpe-ansible/ansible-collection-observability/issues/126)) ([38bb5c3](https://github.com/jpe-ansible/ansible-collection-observability/commit/38bb5c3579a5cf0f8ddca67273732caee53ca1e3))

## [0.22.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.21.0...v0.22.0) (2026-12-27)


### Features

* **grafana_stack:** alert when the Codex limit is reset ([#123](https://github.com/jpe-ansible/ansible-collection-observability/issues/123)) ([d98c605](https://github.com/jpe-ansible/ansible-collection-observability/commit/d98c605988975b655f09786f4cb3734575ee058f))

## [0.21.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.20.0...v0.21.0) (2026-12-26)


### Features

* **prometheus:** load the lane duty, price and shared-model rules ([#120](https://github.com/jpe-ansible/ansible-collection-observability/issues/120)) ([8ae4603](https://github.com/jpe-ansible/ansible-collection-observability/commit/8ae4603a9d9890623afe6767218e68ea48b14cd6))

## [0.20.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.19.1...v0.20.0) (2026-12-26)


### Features

* **cribl-stream:** send Langfuse SDK spans to Langfuse only ([#117](https://github.com/jpe-ansible/ansible-collection-observability/issues/117)) ([9dacfdf](https://github.com/jpe-ansible/ansible-collection-observability/commit/9dacfdfc8a869647b905cacdc65474e6ea49f8a9))

## [0.19.1](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.19.0...v0.19.1) (2026-12-26)


### Bug Fixes

* **roles:** run the container detection in check mode ([#113](https://github.com/jpe-ansible/ansible-collection-observability/issues/113)) ([9c9d51e](https://github.com/jpe-ansible/ansible-collection-observability/commit/9c9d51e6dca56050a9282e8d71495be3757e0e0f))

## [0.19.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.18.0...v0.19.0) (2026-12-26)


### Features

* **grafana_stack:** deliver the hourly capacity report ([#107](https://github.com/jpe-ansible/ansible-collection-observability/issues/107)) ([54188ad](https://github.com/jpe-ansible/ansible-collection-observability/commit/54188ad6c9c7295995be8641f1a01b030e15739c))
* **prometheus_stack:** send a token with the oMLX status scrape ([#109](https://github.com/jpe-ansible/ansible-collection-observability/issues/109)) ([e009f3c](https://github.com/jpe-ansible/ansible-collection-observability/commit/e009f3cbde031a3e162f662b49374a4d676daaec))

## [0.18.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.17.0...v0.18.0) (2026-12-26)


### Features

* **prometheus_stack:** scrape oMLX request counts ([#104](https://github.com/jpe-ansible/ansible-collection-observability/issues/104)) ([7f58704](https://github.com/jpe-ansible/ansible-collection-observability/commit/7f5870431f9649893cbac7350eec827d0d79cb81))

## [0.17.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.16.0...v0.17.0) (2026-12-26)


### Features

* **grafana_stack:** alert on AI agent efficiency ([#99](https://github.com/jpe-ansible/ansible-collection-observability/issues/99)) ([c904fec](https://github.com/jpe-ansible/ansible-collection-observability/commit/c904fec39a8a5e5c1a4a91e30116b49aba026b02))


### Bug Fixes

* **prometheus_stack:** read the quota windows with paths the exporter supports ([#100](https://github.com/jpe-ansible/ansible-collection-observability/issues/100)) ([1bef6df](https://github.com/jpe-ansible/ansible-collection-observability/commit/1bef6dfbf6ed7358c7cffbededdd787fc20704d0))

## [0.16.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.15.1...v0.16.0) (2026-12-25)


### Features

* **cribl_stream:** collect scheduled runs of private repositories ([#95](https://github.com/jpe-ansible/ansible-collection-observability/issues/95)) ([b4bfd01](https://github.com/jpe-ansible/ansible-collection-observability/commit/b4bfd01f328e4b8cfa6c42e7657e3d7ce4d87a12))


### Bug Fixes

* **grafana_stack:** read failed scheduled runs from the job metric ([#91](https://github.com/jpe-ansible/ansible-collection-observability/issues/91)) ([9ce8f9f](https://github.com/jpe-ansible/ansible-collection-observability/commit/9ce8f9f782cc49083b02af694759d107037b0026))
* **grafana_stack:** read the share of failed pull request CI from the job metric ([#94](https://github.com/jpe-ansible/ansible-collection-observability/issues/94)) ([8ad6c7c](https://github.com/jpe-ansible/ansible-collection-observability/commit/8ad6c7ccee9be172fc257842b969957345ebdf85))

## [0.15.1](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.15.0...v0.15.1) (2026-12-25)


### Bug Fixes

* **cribl_stream:** send each field of JSON events to Splunk once ([#84](https://github.com/jpe-ansible/ansible-collection-observability/issues/84)) ([6753e1b](https://github.com/jpe-ansible/ansible-collection-observability/commit/6753e1b2041b98c9da5a53a53e16e7c981bcead3))
* **grafana_stack:** match the AI telemetry rules to their metrics ([#81](https://github.com/jpe-ansible/ansible-collection-observability/issues/81)) ([14e5aca](https://github.com/jpe-ansible/ansible-collection-observability/commit/14e5aca300ec73933b60aa1268f3a41f7d97a3b7))

## [0.15.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.14.1...v0.15.0) (2026-12-25)


### Features

* **grafana_stack:** alert on failed scheduled runs and silent safety sensors ([#87](https://github.com/jpe-ansible/ansible-collection-observability/issues/87)) ([14b644c](https://github.com/jpe-ansible/ansible-collection-observability/commit/14b644c779bbbf8b773e71521991cc8c3cea557f))


### Bug Fixes

* **grafana_stack:** page only when two agent executors fail ([#86](https://github.com/jpe-ansible/ansible-collection-observability/issues/86)) ([ac59e8e](https://github.com/jpe-ansible/ansible-collection-observability/commit/ac59e8e6a849d071dca92c41bcc1f5a4a45d1f0f))

## [0.14.1](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.14.0...v0.14.1) (2026-12-25)


### Bug Fixes

* **ntfy_docker:** keep the webhook address out of the log ([#80](https://github.com/jpe-ansible/ansible-collection-observability/issues/80)) ([8d508ec](https://github.com/jpe-ansible/ansible-collection-observability/commit/8d508ec93d4eb58b597e58f4e17a4ebe1f1e8622))

## [0.14.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.13.0...v0.14.0) (2026-12-25)


### Features

* **cribl_stream:** describe the options that a deployment sets ([#77](https://github.com/jpe-ansible/ansible-collection-observability/issues/77)) ([4f7f923](https://github.com/jpe-ansible/ansible-collection-observability/commit/4f7f923b8d333f9ea99a8dad7310ed9adbfae4ac))

## [0.13.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.12.0...v0.13.0) (2026-12-24)


### Features

* **cribl_stream:** store agent evaluation results as metrics ([#73](https://github.com/jpe-ansible/ansible-collection-observability/issues/73)) ([e8a5b28](https://github.com/jpe-ansible/ansible-collection-observability/commit/e8a5b280d745f4f504eebe782e51d0629b58b68e))
* **cribl_stream:** store the complete macOS log in the archive ([#71](https://github.com/jpe-ansible/ansible-collection-observability/issues/71)) ([b850a7c](https://github.com/jpe-ansible/ansible-collection-observability/commit/b850a7cf83d8a3b1260a0dc111cdeb3d3cd78831))
* **status_stack:** let a watched target carry its own alerts ([#74](https://github.com/jpe-ansible/ansible-collection-observability/issues/74)) ([1761dd8](https://github.com/jpe-ansible/ansible-collection-observability/commit/1761dd86c2b4b5bc3c1022d2159682722506eedb))

## [0.12.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.11.0...v0.12.0) (2026-12-24)


### Features

* **grafana_stack:** load the hard drive pool alert rules ([#68](https://github.com/jpe-ansible/ansible-collection-observability/issues/68)) ([f775f13](https://github.com/jpe-ansible/ansible-collection-observability/commit/f775f13b57cf9143d206614bed2fcb2407e50918))

## [0.11.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.10.2...v0.11.0) (2026-12-24)


### Features

* **cribl_stream:** keep the home alarm, availability and power metrics for Splunk ([#65](https://github.com/jpe-ansible/ansible-collection-observability/issues/65)) ([8c49152](https://github.com/jpe-ansible/ansible-collection-observability/commit/8c49152d4afc9ce1848f03161b458cbd0e713891))

## [0.10.2](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.10.1...v0.10.2) (2026-12-24)


### Bug Fixes

* **unpoller:** render the architecture without gathered facts ([#60](https://github.com/jpe-ansible/ansible-collection-observability/issues/60)) ([674077b](https://github.com/jpe-ansible/ansible-collection-observability/commit/674077b32f22314ac5875c592e1ec243fc91b003))

## [0.10.1](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.10.0...v0.10.1) (2026-12-24)


### Bug Fixes

* **node_exporter:** render the architecture without gathered facts ([#57](https://github.com/jpe-ansible/ansible-collection-observability/issues/57)) ([b20b591](https://github.com/jpe-ansible/ansible-collection-observability/commit/b20b591ebb30651c59feac6a0e5a5ad67a7a2ced))

## [0.10.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.9.0...v0.10.0) (2026-12-24)


### Features

* describe the arguments of network_quality, netmon and github_actions_exporter ([#52](https://github.com/jpe-ansible/ansible-collection-observability/issues/52)) ([c84ca68](https://github.com/jpe-ansible/ansible-collection-observability/commit/c84ca681ab9444974a7cced4896c62dfaf9fa2e1))
* **status_stack:** add a download client health probe ([#53](https://github.com/jpe-ansible/ansible-collection-observability/issues/53)) ([2f8be32](https://github.com/jpe-ansible/ansible-collection-observability/commit/2f8be32328034cc5676ce13615a826000654a8fd))

## [0.9.0](https://github.com/jpe-ansible/ansible-collection-observability/compare/v0.8.0...v0.9.0) (2026-12-24)


### Features

* **agent:** qwen-code-local run j-59a9e07829a1cf47 ([6ba3e56](https://github.com/jpe-ansible/ansible-collection-observability/commit/6ba3e56f42d831264c32331d5c058c5ad5f2448e))
* **agent:** qwen-code-local run j-a6f2ed549c8514e9 ([b089ba3](https://github.com/jpe-ansible/ansible-collection-observability/commit/b089ba39c8be362b6839b51b7c0fda42064e8077))
* describe the arguments of ntfy_docker and service_deadman and ntfy_unit_failure ([#44](https://github.com/jpe-ansible/ansible-collection-observability/issues/44)) ([b089ba3](https://github.com/jpe-ansible/ansible-collection-observability/commit/b089ba39c8be362b6839b51b7c0fda42064e8077))
* describe the arguments of status_stack and healthchecks_docker ([#48](https://github.com/jpe-ansible/ansible-collection-observability/issues/48)) ([6ba3e56](https://github.com/jpe-ansible/ansible-collection-observability/commit/6ba3e56f42d831264c32331d5c058c5ad5f2448e))
* describe the arguments of unifi_metrics and prometheus_pve_exporter and syslog_forwarder ([#43](https://github.com/jpe-ansible/ansible-collection-observability/issues/43)) ([62b082f](https://github.com/jpe-ansible/ansible-collection-observability/commit/62b082f2f9c6deca708ec831cfe0e1e74228aa05))
* **grafana_stack:** deploy grafana-dashboards v1.67.1 ([#47](https://github.com/jpe-ansible/ansible-collection-observability/issues/47)) ([f000a76](https://github.com/jpe-ansible/ansible-collection-observability/commit/f000a7696046b59d702db5a6fde99dfb31d5b775))


### Bug Fixes

* **cribl_stream:** count the message limit in bytes ([#50](https://github.com/jpe-ansible/ansible-collection-observability/issues/50)) ([9cc3d42](https://github.com/jpe-ansible/ansible-collection-observability/commit/9cc3d42a2c9cd78016712cf63f6d7951401579a6))
* **cribl_stream:** prove the way of a Grafana alert beside the role ([#49](https://github.com/jpe-ansible/ansible-collection-observability/issues/49)) ([449cfc3](https://github.com/jpe-ansible/ansible-collection-observability/commit/449cfc32455940b18b830f269c61be82ff93aa9e))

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
