# 업비트 #6957 · 상장 공지 전 72시간과 입금 개시 구간

**USDGO · POPCAT · TURBO**  /  2026년 12월 31일  /  KST (UTC+9)  /  [공지 원문](https://upbit.com/service_center/notice?id=6957)  /  [거래 CSV](postmortem_txs_20261231.csv) · [주소 CSV](postmortem_discovered_wallets_20261231.csv) · [검색 화면](upbit_postmortem_20261231_usdgo_popcat_turbo.html)

## 핵심 결론

1. **업비트가 세 종목을 준비했다는 공지 전 직접 증거는 확인하지 못했다.** 가장 이른 발행 관측은 USDGO 8개(T-38:44:27)였다. 10 + 59,990의 발행 합계 60,000은 T-31:37:59에 완성됐고 업비트 연결은 미확인이다.
2. **실제 사전 관심 신호는 T4에 남았다.** 첫 저장 결과는 T-00:32:38, 두 번째는 T-00:25:28이다. POPCAT 70점·TURBO 58점은 감시 대상 선정에 쓸 수 있었다. TURBO를 T3에 넣어도 공지 전 정수 일치 0쌍이다. 로고 3종의 수정 시각은 T+00:17:10이다.
3. **가장 명확한 흔적은 공지 뒤 집금이다.** USDGO는 T+00:26:55부터 공동 서명 수수료 지급원이 쓰인 두 계정으로 104건이 모였다. 최종 잔액은 4,020,204.961017개다. USDGO 5 + 99,995도 공지 뒤였다. TURBO 6건은 가스 지급 48~84초 뒤 집금됐다. POPCAT은 USDGO와 같은 중계 주소·수수료 지급원으로 637.83871개를 집금한 뒤 1개를 재전송했다.

기준 공지는 2026-12-31 13:27:48 (T+00:00:00)이다. 조사 시작점은 2026-12-28 13:27:48 (T-72:00:00), 마지막 HTTP 기록은 2026-12-31 14:37:02 (T+01:09:14)이다. Ethereum 잔액·이동 기준은 #26,748,210 2026-12-31 14:34:47 (T+01:06:59), Solana 잔액 대조 기준은 슬롯 488,078,897 2026-12-31 14:34:57 (T+01:07:09)이다. 후속 표본과 확정성 차이는 아래에 표시했다.

공지는 USDGO의 원화·BTC·USDT 거래 개시를 15:00(T+01:32:12), POPCAT의 BTC·USDT와 TURBO의 USDT 거래 개시를 16:00(T+02:32:12)로 **예정**했다. 공지상 입출금 개시 기한은 각각 14:57:48(T+01:30:00)과 15:27:48(T+02:00:00)이다. 마켓 코드 등재와 실제 주문·입금 개시 시각은 다를 수 있다.

**원화 상장만의 별도 사전 절차는 입증되지 않았다.** USDGO에서는 발행 권한을 역추적할 수 있었지만 발행 경로는 업비트로 이어지지 않았다. 반면 공지 뒤 USDGO와 POPCAT은 중계 주소와 수수료 지급원을 공유했다. TURBO는 필요한 ETH를 중계 주소로 보내 집금했다. 이 표본에서 구별되는 요인은 마켓 구분보다 체인의 수수료 처리 방식이다.

## 통합 타임라인

| 시각 KST | 공지 기준 | 대상 | 관측 | 트랜잭션 |
| --- | --- | --- | --- | --- |
| 2026-12-28 13:27:48 | T-72:00:00 | 전체 | 사전 관찰 시작 |  |
| 2026-12-28 14:47:42 | T-70:40:06 | Solana | 시드와 집금 수수료 지급원의 구간 첫 공동 서명 · 다른 종목 | [466MFGVG6…ZDCEj](https://solscan.io/tx/466MFGVG6eB9caDBxWngRrgAwEnhJfgutuGFXVAMBREEGQzFbfkqeonhngUhP48xA54APDL8c5odyoWuJz7ZDCEj) |
| 2026-12-28 22:58:09 | T-62:29:39 | POPCAT | 직접 상대 지갑이 7,421.47178052 수신 · 제3자 서명 | [3k7ECdZyS…uUKu4](https://solscan.io/tx/3k7ECdZyS876XBtimpjuMVJJN1gzYqBDkwRpEWGjaUixneX1hhmPTNLzh8QuoYF84dDu5nzMrG2W61xcd37uUKu4) |
| 2026-12-28 22:59:32 | T-62:28:16 | POPCAT | 83초 뒤 전량 재송금 | [5Th3H4jrp…WsgDu](https://solscan.io/tx/5Th3H4jrpTAZb4NYQb8U8hwSwhyiuxgdmCMLkYaARRC7mJ1beAKztCkEnBLvKKrDAGhMufEbLsg48DwXdpbWsgDu) |
| 2026-12-29 22:43:21 | T-38:44:27 | USDGO | 발행 8 → B | [4AGirJqGH…zKCQ7](https://solscan.io/tx/4AGirJqGHHTLcjexsytDz5BBa9Z4ttwUGS7ktkxhQbitqPkyCcJq7fiuqgmNhJDAM5T7DF2up6FBFbB8YP4zKCQ7) |
| 2026-12-29 23:29:39 | T-37:58:09 | USDGO | B에 0.001607525 SOL | [5vPz8zSmQ…qEFu5](https://solscan.io/tx/5vPz8zSmQ72bqyE8nKCs3RHkUXdgU3atGUG3c6C1hpGsBPoHNhxMjJTzCzDr83ikBBkex25XNMcyJEoSybfqEFu5) |
| 2026-12-29 23:29:55 | T-37:57:53 | USDGO | B가 8 전송 | [SUZ37nv67…N8u2x](https://solscan.io/tx/SUZ37nv67J9WHXuHef8TSvKc2xtKRf68r8b34EJSSvyEGjmjKjbe73inWaQs7YaipWkbejTQgDW5mjvh94N8u2x) |
| 2026-12-29 23:30:32 | T-37:57:16 | USDGO | 다음 계정이 8 재전송 | [5PxgA5Qka…mhiQk](https://solscan.io/tx/5PxgA5QkaGqeYNvEccTxRmHHe9nw51BxkQGcki5twCqx9cbh19vFeDwSWCbHgQKzASPYxdZHx2jkhM2AUBUmhiQk) |
| 2026-12-29 23:34:57 | T-37:52:51 | USDGO | B로 7.8177 회송 | [2jrdvsGiA…qqQ2x](https://solscan.io/tx/2jrdvsGiAFYFPrhkeSEbGZRsP7RAdqPdQyDQa4wsoJpTc8xM9Zp9QAtw4md3efAMpEhnnAd2zBr8UuWDbD4qqQ2x) |
| 2026-12-30 03:57:54 | T-33:29:54 | USDGO | O에 ATA 생성 및 10 발행 | [3wChDEMx9…yewXP](https://solscan.io/tx/3wChDEMx9hf1vWWZUJ8WFQURjyCMLxH5qymNouD9cGAmrXjFyX5C8zcvzf7Eeizw4PrLxu6k1HCo6NsXXJRyewXP) |
| 2026-12-30 04:16:30 | T-33:11:18 | USDGO | O에 0.001707225 SOL | [rZLt9PC4y…1Fq5i](https://solscan.io/tx/rZLt9PC4yTx2whhjRdmva44WqaKfQq4AkYUaUB5nUzuFDX2nD4WBBUv43cqU8XDQvakAYkD8D258nG6o8b1Fq5i) |
| 2026-12-30 04:16:48 | T-33:11:00 | USDGO | O → Q 1.01 | [5yAB1YEPG…jVYd1](https://solscan.io/tx/5yAB1YEPGtdAqu126Nre98dp1x5a17ggbRhBcA942R3Ac4uBkRtZtNAjGLr7e6mLXmiyhubYPcCsjPRaNhqjVYd1) |
| 2026-12-30 04:36:03 | T-32:51:45 | USDGO | Q → O 1 반환 | [4FG9QX3iU…w5SWJ](https://solscan.io/tx/4FG9QX3iUX8Boiqgs2MgQzhVhNogEjg4uq1Rh4g55oiFjB5B1rwBZ2LQpXvDq91P536HGF9SakfgsnY7DM4w5SWJ) |
| 2026-12-30 05:49:49 | T-31:37:59 | USDGO | O에 59,990 추가 발행 | [35uEQk7tC…7RBU1](https://solscan.io/tx/35uEQk7tCMby1eszUA2nefrMyRbjLsCP3MLVhP6UzmzWV4ToxHtZJ8KAa83u5eMeUvLoUGPwMYVcivsEw987RBU1) |
| 2026-12-30 06:09:57 | T-31:17:51 | USDGO | O에 두 번째 0.001707225 SOL | [3WuFf62Vb…EWBnu](https://solscan.io/tx/3WuFf62Vbc9JTWeyoCzs1wg8QWimNZdGW76US7UQYbV6SuNocARcFExjnbrCPCAqwvT8sJ1vQFEanh2dtqQEWBnu) |
| 2026-12-30 06:10:26 | T-31:17:22 | USDGO | O → Q 52,889 | [3aayFavYz…C58iu](https://solscan.io/tx/3aayFavYzy1Qy2akKBbeiYQinw5jYjongbiw4naqqqZwnyxEnqzNxkJaCziHMTJTBXRnpHEbFG9chdnyATTC58iu) |
| 2026-12-30 22:09:05 | T-15:18:43 | USDGO | Q 스왑 50 | [5RCZ6548k…L6T9x](https://solscan.io/tx/5RCZ6548kpLQYncpYWFQWqE4RCrWD4Xqz1i2CxpHySoVRehYaTcDiPqF5aY6QVmP7xsysXccLLqwkybBEEJL6T9x) |
| 2026-12-30 22:09:29 | T-15:18:19 | USDGO | Q 스왑 50 | [3n63iePoy…ng9BY](https://solscan.io/tx/3n63iePoywS6AiaiwbcgpPqivRLhw7p7n4QbCh2w2oc4ZWct8gyuyizvRAXrdadmM9gaxQV9CxJ7UcRKdctng9BY) |
| 2026-12-30 22:31:32 | T-14:56:16 | USDGO | Q 스왑 42,785 | [T56bSe2cR…yig1X](https://solscan.io/tx/T56bSe2cRvxSSGqydRSwdSWmDvrNUemU5iu5FVGb5dqPHNxcyr8pqQ2uurzMKkTSRYVb1YgxLGC19S4SMHyig1X) |
| 2026-12-30 22:33:47 | T-14:54:01 | TURBO | 공지 전 최대 단일 이동 254,652,453 · 시드 밖 | [0xee8b4f4…780e5](https://etherscan.io/tx/0xee8b4f497ce55b24b92c1b0979e96a093acaa7cd5002079425c3e00744c780e5) |
| 2026-12-31 12:55:10 | T-00:32:38 | Track 4 | 사전 실행 1 완료 |  |
| 2026-12-31 13:02:20 | T-00:25:28 | Track 4 | 사전 실행 2 완료 |  |
| 2026-12-31 13:27:48 | T+00:00:00 | 전체 | [공지 #6957](https://upbit.com/service_center/notice?id=6957) 게시 |  |
| 2026-12-31 13:28:59 | T+00:01:11 | TURBO | 별도 집중 유입 시작 · 업비트 귀속 보류 | [0xfc965dd…71d91](https://etherscan.io/tx/0xfc965dd55fa140f6da7c71c1f0617ee173d1609d4df4c3aa84258ade46571d91) |
| 2026-12-31 13:33:43 | T+00:05:55 | USDGO | 집금 참여 주소 중 가장 빠른 확인 입금 99.000999 · 외부 렌트 | [4sjkrUf9o…Eon1Q](https://solscan.io/tx/4sjkrUf9ojXbV2By7ACwzo4uMfXR39ctqyhYwo8yTeDJE8KTQmU8K8kygm6Y1dVEF3xXM9j3WgGqA6S2TkkEon1Q) |
| 2026-12-31 13:42:59 | T+00:15:11 | ETH | 출금 풀 → 0x96ec6b5…f9585 0.299809708108266 ETH | [0xb9c8ddc…ed08a](https://etherscan.io/tx/0xb9c8ddc1bde2939a6e7326e186dcddc92f9dac394a1086eeddc7d9a5202ed08a) |
| 2026-12-31 13:44:58 | T+00:17:10 | CDN | 로고 세 종목 Last-Modified |  |
| 2026-12-31 13:54:33 | T+00:26:45 | CDN | USDGO 백서 Last-Modified |  |
| 2026-12-31 13:54:43 | T+00:26:55 | USDGO | 7egE1cj5N…vgUcs ATA 생성 및 첫 집금 | [44NMfKn1S…EahhV](https://solscan.io/tx/44NMfKn1SqQAaChnRk4P6kxFywYmdA4urZ26d1oCV99ZA1bYqXo6TePaLXz3PAyEiuMAFccLRmVie4m2817EahhV) |
| 2026-12-31 13:55:43 | T+00:27:55 | 업비트 API | USDGO deposit_only |  |
| 2026-12-31 13:58:51 | T+00:31:03 | USDGO | 9AEoEkC7j…vfZ4w ATA 생성 및 첫 집금 | [474LDvEx2…Q1UCr](https://solscan.io/tx/474LDvEx2AH36RmguPHJ2tBSZDQcvyojQz155r3C5TBXBnTn7smw9t4F9uovgmAVqLcpHz6h2Frxvrp5t9JQ1UCr) |
| 2026-12-31 13:59:25 | T+00:31:37 | 업비트 API | USDGO deposit_only |  |
| 2026-12-31 14:00:59 | T+00:33:11 | TURBO | 0xa9c84e9…a32b3 기존 시드 입금 19,576.922 | [0xb21f69d…90441](https://etherscan.io/tx/0xb21f69d83e4e8272eb147ca71f345398aef665a5e95d6002436dbf8de1490441) |
| 2026-12-31 14:04:23 | T+00:36:35 | ETH | 0xa9c84e9…a32b3로 0.000055 ETH 지급 | [0xed50afa…91504](https://etherscan.io/tx/0xed50afa0af703f8fe6a66b0aca9702c09ba514993a47505c7b830607db891504) |
| 2026-12-31 14:05:11 | T+00:37:23 | TURBO | 0x96ec6b5…f9585에 19,576.922 집금 · 48초 | [0x183993a…45ed7](https://etherscan.io/tx/0x183993a8529e1e39d171e322664ed037d98184adf62301257dfdab7bd7645ed7) |
| 2026-12-31 14:08:27 | T+00:40:39 | 업비트 API | USDGO deposit_only |  |
| 2026-12-31 14:10:11 | T+00:42:23 | TURBO | 0x4ae78a3…5edd2 기존 시드 입금 10,289 | [0x671a608…1460c](https://etherscan.io/tx/0x671a608453d3aa1479468013119ad73f911964bdbb3738ed8830897045b1460c) |
| 2026-12-31 14:14:59 | T+00:47:11 | POPCAT | USDGO와 공통인 C4KZ… 입금 주소에 315.94871 | [5MoBJWqCd…vpvLX](https://solscan.io/tx/5MoBJWqCdqZ4E2kUXEZUx1LiJkVoJ3ZqKhaw8en9bJCrjZV489BMGEPTkRM2mWebTKUJf6DHPBR7d2n7hwqvpvLX) |
| 2026-12-31 14:15:42 | T+00:47:54 | POPCAT | 같은 중계 주소에 321.89 | [1jSiHqdtJ…uX3Sh](https://solscan.io/tx/1jSiHqdtJqbmmKH8rS2q5MiN5sSEDPCx2uvXtTcxVf7Ps9wN6UwaFbSRGKKKyQ4QegsHi6turPQuPDXYFHuX3Sh) |
| 2026-12-31 14:17:01 | T+00:49:13 | 업비트 API | TURBO deposit_only · USDGO deposit_only |  |
| 2026-12-31 14:17:46 | T+00:49:58 | USDGO | 중계 B9k2…에 5 입금 | [2U9ZAGWeM…Yp8Um](https://solscan.io/tx/2U9ZAGWeMXf531Eytp7HZJhxpu7fmsMPRfxDaXs5xpMVyZb2tpkKf9ebnaAMm3EWGUD9o9AqEkMGh68drNXYp8Um) |
| 2026-12-31 14:17:47 | T+00:49:59 | POPCAT | 637.83871 집금 및 첫 목적지 ATA 생성 | [4oEWW3yuu…pX2so](https://solscan.io/tx/4oEWW3yuuPkkuTWaUN5KFGVAQKknd7UfxUFanY4QFrSX7TUqPbYBxhrFCQDhFtVsLjDXUUBQ3o1y7Q1q6CVpX2so) |
| 2026-12-31 14:17:59 | T+00:50:11 | TURBO | 0xc20b57f…5f9b4 기존 시드 입금 474,433.379 | [0x7b3938b…06bf8](https://etherscan.io/tx/0x7b3938b5cceeb351699a5cc3052eb348cf8ea4c6c94e00f861ab919de0506bf8) |
| 2026-12-31 14:18:21 | T+00:50:33 | POPCAT | 34초 뒤 1 재전송 및 두 번째 ATA 생성 | [2pGL1ETUs…7Juuj](https://solscan.io/tx/2pGL1ETUsBrFiSLtcaaXE3qB6uF92wGBzcLqDPcYvUDgA9xE6UttUbdAyVhHsMzk7LtNo6iH1PqUQYCv7kZ7Juuj) |
| 2026-12-31 14:18:45 | T+00:50:57 | USDGO | 같은 송신자가 99,995 추가 · 잔액 100,000 | [2r4eRqPRa…up9jd](https://solscan.io/tx/2r4eRqPRaScVyn6vvi2LvQ86xWMmBYSYbZhmVS9bfo6SfoCPWEcrBXj36FPL3YdDkdUuQ9oLHan9BL2nQ2cup9jd) |
| 2026-12-31 14:18:48 | T+00:51:00 | USDGO | 중계에서 5 집금 | [45aDEYRNk…omKMH](https://solscan.io/tx/45aDEYRNkcD2VAwc6inUQvpPXU3mesdQYdeLdVWxLdk2At9tLvZpn3p7D78KgKrKd9LdESoPsDusvq4shAcomKMH) |
| 2026-12-31 14:20:59 | T+00:53:11 | TURBO | 0xe471295…42e33 기존 시드 입금 69,204.245 | [0x662a78c…d2473](https://etherscan.io/tx/0x662a78cf41f689eea183c6a32e98432e7a3acbc68b627b426c0adb7e535d2473) |
| 2026-12-31 14:21:11 | T+00:53:23 | ETH | 0x4ae78a3…5edd2로 0.000055 ETH 지급 | [0x9c677ae…fef37](https://etherscan.io/tx/0x9c677aecd2d1d723df4efe85cfe65917bf9c4c1de2a0a14c0a7655b0e8ffef37) |
| 2026-12-31 14:21:47 | T+00:53:59 | TURBO | 0xda3be7f…86b19 기존 시드 입금 3,507,541 | [0x8edd58e…b1f5f](https://etherscan.io/tx/0x8edd58ea6405432663a48da33c8ed0516b7f59581c9cde444a93a3f78c5b1f5f) |
| 2026-12-31 14:22:23 | T+00:54:35 | TURBO | 0x96ec6b5…f9585에 10,289 집금 · 72초 | [0x342e5fc…b7619](https://etherscan.io/tx/0x342e5fc5c9195b2c4df800f5b2c39f48dd12486dd937b1f945a722ca7dfb7619) |
| 2026-12-31 14:23:14 | T+00:55:26 | USDGO | 두 ATA의 성공 거래 합계와 실제 잔액 일치 |  |
| 2026-12-31 14:23:48 | T+00:56:00 | USDGO | 99,995 후속 집금 · 잔액 대조 상단 이후 별도 표본 | [3N5oBuEF5…Yxia6](https://solscan.io/tx/3N5oBuEF5WUD5vrAKegTQPJxFaK9u97SkrYhfuJYJ6HDA9ui7dznMxnnQt8JTL3VLaQpXkRVtsNDw4YCL8ZYxia6) |
| 2026-12-31 14:24:17 | T+00:56:29 | USDGO | 8.289999 재송금 | [3fkss7Gn4…egqZ1](https://solscan.io/tx/3fkss7Gn4F3o9oi3Dvvh5PDhPQ1HDq4ccqzV4U5eVunEon4KjtEucNyzzSTGnumFvXJGKzxN6xxK8GYyajzegqZ1) |
| 2026-12-31 14:24:35 | T+00:56:47 | TURBO | 집금처에서 0xa19e004…415e6로 17,576.922 이동 | [0x447e72a…94ac7](https://etherscan.io/tx/0x447e72a721accb0c0e760c67991519978d1224a96fc3a7b201d9a0af89294ac7) |
| 2026-12-31 14:25:07 | T+00:57:19 | 업비트 API | TURBO deposit_only · USDGO deposit_only · POPCAT deposit_only |  |
| 2026-12-31 14:26:23 | T+00:58:35 | ETH | 0x81f9ae4…1eb54로 0.000055 ETH 지급 | [0x6a8713e…733c2](https://etherscan.io/tx/0x6a8713e1a42c03b2c406214d1b9a2bd80c4e210a519e7513907d7904fdc733c2) |
| 2026-12-31 14:26:23 | T+00:58:35 | ETH | 0xc20b57f…5f9b4로 0.000055 ETH 지급 | [0xefadb7e…5de20](https://etherscan.io/tx/0xefadb7e2bab5ebbc4ac575470a3e71c6460507ac2f1589488cf8c4e0e595de20) |
| 2026-12-31 14:26:23 | T+00:58:35 | TURBO | 0xd62555a…12d97 기존 시드 입금 25,000,000 | [0x84bd2aa…f3613](https://etherscan.io/tx/0x84bd2aa7053be73e0eccf43a2438c0c0fde7e1d0a4424e525f8ab8a43f0f3613) |
| 2026-12-31 14:26:47 | T+00:58:59 | TURBO | 0xd62555a…12d97 기존 시드 입금 15,000,000 | [0x81f9351…c78b2](https://etherscan.io/tx/0x81f9351849c1ba52a0ce31678bb9bd4229c15a3e419dc8cddffd90a3d04c78b2) |
| 2026-12-31 14:27:11 | T+00:59:23 | TURBO | 0xd62555a…12d97 기존 시드 입금 9,000,000 | [0x83c00d9…28e89](https://etherscan.io/tx/0x83c00d9b75589d89af33879b897a3beae0e70f15f8f44a75181aa89516828e89) |
| 2026-12-31 14:27:35 | T+00:59:47 | TURBO | 0x96ec6b5…f9585에 304,282.7 집금 · 72초 | [0xb5203e0…48a71](https://etherscan.io/tx/0xb5203e0bd54a56c191e66203926973e13b7ac9d133927d2c40a49c9552e48a71) |
| 2026-12-31 14:27:35 | T+00:59:47 | TURBO | 0x96ec6b5…f9585에 474,433.379 집금 · 72초 | [0xdc28e34…0d686](https://etherscan.io/tx/0xdc28e3487a1cdba4a501d79050b1b0bc2349a2e4746cca42d39b7cab9080d686) |
| 2026-12-31 14:28:30 | T+01:00:42 | 업비트 API | TURBO working · USDGO working · POPCAT deposit_only |  |
| 2026-12-31 14:28:52 | T+01:01:04 | POPCAT | 181.236184 추가 수신 | [3LnMCdws6…fpEdR](https://solscan.io/tx/3LnMCdws6KvKS6L5mFK2Tczax3yn7YncH5b2SBBCCmVixZdht9B64Uh8278e7pj7pMXnm2DcRVoqnBcdbGDfpEdR) |
| 2026-12-31 14:28:52 | T+01:01:04 | POPCAT | 544.5491097 추가 수신 | [2pLhUJKpv…RSXk8](https://solscan.io/tx/2pLhUJKpv4RknL3o9vStGqghhHAXTtCN56QcKqLbEuhMyReDWUi6DtnDM2L6KBZCcyUo6syHejfkYQiVCtgRSXk8) |
| 2026-12-31 14:29:53 | T+01:02:05 | POPCAT | 607.83871 재송금 | [4YjRDTZPV…tuENY](https://solscan.io/tx/4YjRDTZPVLX1k5TbZ44UYZE9mj3qTGa73d7nKDncDpaUrGrUitRNBwvhh2YyTQRD8J65iYf3LnHvQsfFhzXtuENY) |
| 2026-12-31 14:31:59 | T+01:04:11 | ETH | 0xda3be7f…86b19로 0.000055 ETH 지급 | [0xf70d28b…b3b7d](https://etherscan.io/tx/0xf70d28b5d4f60c204d1088784a55ca7c227cf6cc909332852607b79bf7fb3b7d) |
| 2026-12-31 14:31:59 | T+01:04:11 | ETH | 0xe471295…42e33로 0.000055 ETH 지급 | [0x082b41e…8257f](https://etherscan.io/tx/0x082b41e67b269f4ed57b813ce9055a7edec78db076bee430698f42d10008257f) |
| 2026-12-31 14:33:23 | T+01:05:35 | TURBO | 0x96ec6b5…f9585에 3,507,541 집금 · 84초 | [0x91ac634…6af51](https://etherscan.io/tx/0x91ac634437714758571fa377f4342c2e30d92737cea44382158f0ce179e6af51) |
| 2026-12-31 14:33:23 | T+01:05:35 | TURBO | 0x96ec6b5…f9585에 69,204.245 집금 · 84초 | [0xbf8a149…a0545](https://etherscan.io/tx/0xbf8a14908ffbd096cd26ea2da46f30dda104314b47b353a98b22614ff83a0545) |
| 2026-12-31 14:34:47 | T+01:06:59 | ETH | 조회 상단 #26748210 |  |
| 2026-12-31 14:34:57 | T+01:07:09 | Solana | 두 민트의 최종 계정 잔액 재대조 |  |
| 2026-12-31 14:35:00 | T+01:07:12 | 업비트 API | TURBO working · USDGO working · POPCAT working |  |
| 2026-12-31 14:37:02 | T+01:09:14 | 전체 | 최종 HTTP 기록 |  |

## 공식 자산 식별과 검증 기준

공지 본문과 세 주소를 직접 대조했다. 수량은 원시 정수 기준이다. Solana는 확정 거래의 계정 목록·발행 및 전송 명령·내부 명령·전후 토큰 잔액을, Ethereum은 공식 계약의 전송 인덱스와 핵심 영수증·블록별 잔액을 사용했다.

| 자산 | 계약 또는 민트 | 표준 · decimals | 공급량 · 조회 기준 | DexScreener 실측 단가 / 유동성 / 24h 거래량(USD) |
| --- | --- | --- | --- | --- |
| USDGO | 72puLt71H93Z9CzHuBRTwFpL4TG3WZUhnoCC7p8gxigu | Token-2022 · 6 | 1,233,009,915.698990 · 슬롯 488068003 | 정확한 민트의 시장 자료 미확인 |
| POPCAT | 7GCihgDB8fe6KNjn2MYtkzZcRjQy3t9GHdC8uHYmW2hr | SPL Token · 9 | 979,929,695.867245464 · 슬롯 488068008 | [0.0302 / 2,252,215.11 / 3,144,681.69](https://dexscreener.com/solana/FRhB8L7Y9Qq41qZXYLtC2nw8An1RJfLLxRF2x9RwLLMo) |
| TURBO | 0xa35923162c49cf95e6bf26623385eb431ad920d3 | ERC-20 · 18 | 68,999,999,990 · #26747933 | [0.0004775 / 46,719.79 / 12,789.22](https://dexscreener.com/ethereum/0x7baecE5d47f1BC5E1953FBE0E9931D54DAB6D810) |

DexScreener 대표 풀 관측은 POPCAT 2026-12-31 13:56:30 (T+00:28:42), TURBO 2026-12-31 13:56:31 (T+00:28:43)이다. 거래 실행 시세와 구분했다. 미상장 시점의 신호를 재현하기 위해 공지된 세 종목만 예외적으로 분석했으며 타 자산 시세는 대입하지 않았다.

## USDGO · 발행에서 실제 집금까지

민트의 [USDGO 메타데이터](https://static.anchorage-production.com/stablecoins/USDGO/metadata.json)와 Token-2022 확장을 확인했다. 발행 권한 [`55c46an9j…fQWfa`](https://solscan.io/account/55c46an9jumh3PwXQZVs45FEf4xZn68zom6Cz84fQWfa)은 유효 서명자 2명 중 1명이 필요한 계정이다. 관측한 mintToChecked 3건의 실제 서명자·수수료 지급원은 permanentDelegate인 [`C2QJ4HKLW…F4ZDt`](https://solscan.io/account/C2QJ4HKLWzWRNprAmKoyd6YqXouVHFZuLKujdqtF4ZDt)였다. 공지 전 발행 권한 기록은 구간 직전까지 거슬러 확인했다.

| 경로 | 온체인 근거 | 관찰과 판정 |
| --- | --- | --- |
| 발행 → B [`BfxkeGArE…pvePM`](https://solscan.io/account/BfxkeGArE3xtmc1Ui5CBXmn1Wj5MG4LgP8FbtCWpvePM) | [4AGirJqGH…zKCQ7](https://solscan.io/tx/4AGirJqGHHTLcjexsytDz5BBa9Z4ttwUGS7ktkxhQbitqPkyCcJq7fiuqgmNhJDAM5T7DF2up6FBFbB8YP4zKCQ7) · [5vPz8zSmQ…qEFu5](https://solscan.io/tx/5vPz8zSmQ72bqyE8nKCs3RHkUXdgU3atGUG3c6C1hpGsBPoHNhxMjJTzCzDr83ikBBkex25XNMcyJEoSybfqEFu5) | 8 발행, 외부에서 0.001607525 SOL 보충. 8 → 8 → 7.8177의 경로로 일부 회송. |
| 발행 → O [`5ogeSzGWg…L2AuQ`](https://solscan.io/account/5ogeSzGWgrobsUUeYernsw1u1nb5DUDNniN6VnuL2AuQ) | [3wChDEMx9…yewXP](https://solscan.io/tx/3wChDEMx9hf1vWWZUJ8WFQURjyCMLxH5qymNouD9cGAmrXjFyX5C8zcvzf7Eeizw4PrLxu6k1HCo6NsXXJRyewXP) · [35uEQk7tC…7RBU1](https://solscan.io/tx/35uEQk7tCMby1eszUA2nefrMyRbjLsCP3MLVhP6UzmzWV4ToxHtZJ8KAa83u5eMeUvLoUGPwMYVcivsEw987RBU1) | 10과 59,990의 간격 1시간 51분 55초. 두 발행액의 합계 60,000. 중간 1.01 송금과 1 회수로 두 번째 발행 직후 잔액 59,999.99. |
| O → Q [`8jhivVwz6…Wtkyo`](https://solscan.io/account/8jhivVwz6vAdkmtp483NKgTMD31V5gernKn9wkxWtkyo) | [5yAB1YEPG…jVYd1](https://solscan.io/tx/5yAB1YEPGtdAqu126Nre98dp1x5a17ggbRhBcA942R3Ac4uBkRtZtNAjGLr7e6mLXmiyhubYPcCsjPRaNhqjVYd1) · [3aayFavYz…C58iu](https://solscan.io/tx/3aayFavYzy1Qy2akKBbeiYQinw5jYjongbiw4naqqqZwnyxEnqzNxkJaCziHMTJTBXRnpHEbFG9chdnyATTC58iu) | 0.001707225 SOL을 두 번 받은 뒤 18초, 29초 후 각 1.01, 52,889 전송. O 잔액 7,110.99. |
| Q → [`7s1da8Ddu…4or2Z`](https://solscan.io/account/7s1da8DduuBFqGra5bJBjpnvL5E9mGzCuMk1Qkh4or2Z) | [T56bSe2cR…yig1X](https://solscan.io/tx/T56bSe2cRvxSSGqydRSwdSWmDvrNUemU5iu5FVGb5dqPHNxcyr8pqQ2uurzMKkTSRYVb1YgxLGC19S4SMHyig1X) | JUP6 프로그램 경유 50 + 50 + 42,785 스왑. Q 잔액 10,004.01. 상대는 프로그램 소유 계정이며 집금에서 제외. |
| 상위 보유 대조 | [`6LY1JzAFV…ZzkzF`](https://solscan.io/account/6LY1JzAFVZsP2a2xKrtU6znQMQ5h4i7tocWdgrkZzkzF) · [`7s1da8Ddu…4or2Z`](https://solscan.io/account/7s1da8DduuBFqGra5bJBjpnvL5E9mGzCuMk1Qkh4or2Z) | 관측한 두 소유자의 표준 ATA에 각각 622,050.618274 및 67,724,776.581217 보유(슬롯 488072137). 전체 보유자 순위는 429로 미확인. |

O와 B의 가스비 출처는 [`6fQu8HCjX…BciKM`](https://solscan.io/account/6fQu8HCjX9RAvijL6CFhLccD2BV2JgkMCeQRtRCBciKM)와 [`EUJqnixJ8…47Mw8`](https://solscan.io/account/EUJqnixJ8YPSE3Sq25KgPGCE396Nn2uKMdSvwN947Mw8)다. 두 보충액 모두 0.002 SOL 미만이었다. O의 첫 계정 [`ADoAxrYfZ…vixxb`](https://solscan.io/account/ADoAxrYfZamuLsNfSqffiu3DdocDNQH1rHbvo2Nvixxb) 렌트 821,425 lamports는 발행 측이, Q의 첫 계정 렌트는 O가 지급했다. 유사 주소에서 O로 들어온 11,111 lamports는 [57UJ4Nc1X…C38tY](https://solscan.io/tx/57UJ4Nc1X7zRmdaPzZXL4PvkX6EdLUoihWnCWR4zjb6tPFozGmdL9UK79TA7BVFC4twhdvTC55gWZfixv7YC38tY)에서 Q와 주소가 달라 제외했다. 발행 3건의 총량 60,008과 업비트 집금 간 직접 연결은 미확인이다.

### 집금 귀속을 지지하는 독립 근거

1. 기존 시드 [`7mhcgF1DV…hSRc5`](https://solscan.io/account/7mhcgF1DVsj5iv4CxZDgp51H6MBBwqamsH1KnqXhSRc5)가 [`2Jw5hGHsf…QqHHV`](https://solscan.io/account/2Jw5hGHsfU7B62mcD4KnASKGD1WJHQufR1LAM17QqHHV)로 SOL을 4회 보냈다. 13,000 + 11,000 + 18,000 + 16,000 = 58,000 SOL이다. 이 수신자는 다른 두 시드와 40건을 공동 서명했다.
2. 창 밖 소유 주소의 출처만 추가 확인했다. 2026-11-26 12:14:34 (T-841:13:14)과 2초 뒤 [`2Jw5hGHsf…QqHHV`](https://solscan.io/account/2Jw5hGHsfU7B62mcD4KnASKGD1WJHQufR1LAM17QqHHV)에서 [`7egE1cj5N…vgUcs`](https://solscan.io/account/7egE1cj5NwWhakQgCNcLheQ6GvWGqGYswET3Er3vgUcs), [`9AEoEkC7j…vfZ4w`](https://solscan.io/account/9AEoEkC7jw7iHEUZWePG8zLBg8ViVmsYG7GDBpnvfZ4w)로 0.009895 SOL씩 갔다. 두 주소 사이에 0.003 SOL 이동도 있었다. [4nTfL7nHG…o48pF](https://solscan.io/tx/4nTfL7nHGvgavQ5LYeLFep3bWjgyi2u5KZjfp5tyyAkTGXWpWs8GJzaVghwqAbQ8CWBmtNsR1prRRMdBgVDo48pF) · [25YtpyRTb…Vf5wD](https://solscan.io/tx/25YtpyRTbHkDbwdu15g6t9Gb1AiiTfqVqZgVM3DbcYPgfDTtzFT1fTSNB8EbjnpXN1oYMjCzFR5hry69ZuuVf5wD) · [5KAhk4nC2…MYHi5](https://solscan.io/tx/5KAhk4nC2eZTAHpJwxMmotAygVZMqrAFyh8LVNt8dC3GDFAns2nDWfMMkFF3xsvMHjxUG75PiLVQygHrVRYMYHi5). 이때의 SOL 이체로 USDGO 준비 시점은 판단할 수 없다. 창 밖 거래는 CSV 합산에서 제외했다.
3. [`8Ls1xgw2g…j2U6W`](https://solscan.io/account/8Ls1xgw2gDJC2EenQTzNMHMEZZEQmbaKkpLGuKyj2U6W)는 공지 전에 기존 시드와 13건을 공동 서명했고, 공지 뒤 두 집금 ATA를 생성할 때 각각 821,425 lamports의 렌트와 실제 수수료를 냈다. 집금 거래마다 입금 중계 주소도 별도 서명했다. [466MFGVG6…ZDCEj](https://solscan.io/tx/466MFGVG6eB9caDBxWngRrgAwEnhJfgutuGFXVAMBREEGQzFbfkqeonhngUhP48xA54APDL8c5odyoWuJz7ZDCEj)

### 중간 대조 · 14:23:14 KST (T+00:55:26)

| 소유 주소 | USDGO ATA | 첫 생성·수신 | 근거 | 성공 | 송신처 | 잔액(USDGO) |
| --- | --- | --- | --- | --- | --- | --- |
| [`7egE1cj5N…vgUcs`](https://solscan.io/account/7egE1cj5NwWhakQgCNcLheQ6GvWGqGYswET3Er3vgUcs) | [`7vcTYjB8V…EDhse`](https://solscan.io/account/7vcTYjB8V15fDXshk732wSJUzjk17GzMt2fohbVEDhse) | 2026-12-31 13:54:43 (T+00:26:55) | [44NMfKn1S…EahhV](https://solscan.io/tx/44NMfKn1SqQAaChnRk4P6kxFywYmdA4urZ26d1oCV99ZA1bYqXo6TePaLXz3PAyEiuMAFccLRmVie4m2817EahhV) | 42 | 40 | 1,111,101.986105 |
| [`9AEoEkC7j…vfZ4w`](https://solscan.io/account/9AEoEkC7jw7iHEUZWePG8zLBg8ViVmsYG7GDBpnvfZ4w) | [`ECBD9XpHf…TatWJ`](https://solscan.io/account/ECBD9XpHfdhzXhQwF2fkG3N29HmB17bzPxRoS3NTatWJ) | 2026-12-31 13:58:51 (T+00:31:03) | [474LDvEx2…Q1UCr](https://solscan.io/tx/474LDvEx2AH36RmguPHJ2tBSZDQcvyojQz155r3C5TBXBnTn7smw9t4F9uovgmAVqLcpHz6h2Frxvrp5t9JQ1UCr) | 36 | 35 | 1,050,462.283418 |

2026-12-31 14:23:14 (T+00:55:26)에 위 두 계정 합계 2,161,564.269523 USDGO를 getMultipleAccounts로 맞췄다. 중복 제거한 송신자는 66곳이다. [200,010 전송 시도](https://solscan.io/tx/4k7EWyjSAX69X9ny9qhghT78P9phv8GtMEASR1yPjRsyZjUAc6WVLQ3oz4LivGsKrx5iFFkcrixC6MY96xHWPqyQ)는 IllegalOwner로 실행이 취소됐다. 같은 초의 성공한 ATA 생성과 잔액 변동만 반영했다.

**직전 대조 시점** · 슬롯 488,073,512, 2026-12-31 14:15:31 (T+00:47:43)에 9AEoEkC7j…vfZ4w 1,050,462.283418, 7egE1cj5N…vgUcs 702,004.989235로 합계 **1,752,467.272653 USDGO**였다. 그 후 9건이 추가돼 409,096.99687개 증가했다.

중계 계정 66개 중 65개의 서명 이력을 확인했다. 공지 전 기록이 있는 계정은 0개였다. 성공 서명 187건 중 186건의 본문을 확보했다. 외부 입금 109건 중 같은 송수신자에서 0.01~100개 뒤 100개 초과가 온 조합은 26쌍, 합계가 1 단위 정수인 조합은 5쌍이다. 잔액은 재사용될 수 있어 발행과 입금을 동일시하지 않았다.

첫 검증 입금 [4sjkrUf9o…Eon1Q](https://solscan.io/tx/4sjkrUf9ojXbV2By7ACwzo4uMfXR39ctqyhYwo8yTeDJE8KTQmU8K8kygm6Y1dVEF3xXM9j3WgGqA6S2TkkEon1Q)은 2026-12-31 13:33:43 (T+00:05:55)에 99.000999 USDGO였다. [`A77HErqtf…Z4RiR`](https://solscan.io/account/A77HErqtfN1hLLpvZ9pCtu66FEtM8BveoaKbbMoZ4RiR)가 제3자로서 수수료와 렌트를 부담했다. [후속 동일 수량 집금](https://solscan.io/tx/2ySinWM1WRGL6ng79igxK4MvLx26znPjgyPsxXvLo5tzjYK8GtrmvkfUbriarPvP59kYtXXrPP88oW2yuKzFgy5j)이 2026-12-31 14:09:16 (T+00:41:28)에 확인되면서 운영 연관성이 생겼다. 입금만 관측한 시점에 소유자를 특정할 수 없었다. [100개 수신](https://solscan.io/tx/5uzYjo8SsDB8y7JSsQDWmWJXekL2jXSKniEEvockGLdjYytEng6dZEUsmpCg28qLhVUuFRr8fRiRnMbQWE1uLTwg) 뒤 같은 계정에서 [154,810.001998 집금](https://solscan.io/tx/474LDvEx2AH36RmguPHJ2tBSZDQcvyojQz155r3C5TBXBnTn7smw9t4F9uovgmAVqLcpHz6h2Frxvrp5t9JQ1UCr)도 확인했다.

**중계 지갑에서 1만 배수로 맞은 조합은 공지 후 한 쌍이었다.** [`FH1hxr4p8…X5prc`](https://solscan.io/account/FH1hxr4p8mVxfuqRoKRuXEhz3T2hbLd8pmdYTKiX5prc) → [`B9k2MXcQL…o4rYy`](https://solscan.io/account/B9k2MXcQLp8CrysQ3sUAjYBxW39ookqwsc5q4Hto4rYy)의 [5](https://solscan.io/tx/2U9ZAGWeMXf531Eytp7HZJhxpu7fmsMPRfxDaXs5xpMVyZb2tpkKf9ebnaAMm3EWGUD9o9AqEkMGh68drNXYp8Um) + [99,995](https://solscan.io/tx/2r4eRqPRaScVyn6vvi2LvQ86xWMmBYSYbZhmVS9bfo6SfoCPWEcrBXj36FPL3YdDkdUuQ9oLHan9BL2nQ2cup9jd) = **100,000 USDGO**가 59초 만에 완성됐다(2026-12-31 14:18:45 (T+00:50:57)). 두 입금 모두 외부 송신자가 비용을 냈다. [5 집금](https://solscan.io/tx/45aDEYRNkcD2VAwc6inUQvpPXU3mesdQYdeLdVWxLdk2At9tLvZpn3p7D78KgKrKd9LdESoPsDusvq4shAcomKMH)과 300초 뒤 [99,995 집금](https://solscan.io/tx/3N5oBuEF5WUD5vrAKegTQPJxFaK9u97SkrYhfuJYJ6HDA9ui7dznMxnnQt8JTL3VLaQpXkRVtsNDw4YCL8ZYxia6) 모두 공통 지급원과 중계 지갑이 서명했고 중계 잔액이 0이 됐다. 마지막 거래는 14시 23분 중간 잔액 대조 시점보다 34초 뒤의 추가 표본으로, 78건 합계에서는 제외했다. 정수 합산은 입금자의 분할 송금에서도 생긴다.

**최종 대조** · 2026-12-31 14:34:57 (T+01:07:09) 슬롯 488,078,897까지 중복 없는 중계 주소 82곳에서 두 목적지로 들어온 104건의 합은 4,020,213.251016이다. [외부로 8.289999 재송금](https://solscan.io/tx/3fkss7Gn4F3o9oi3Dvvh5PDhPQ1HDq4ccqzV4U5eVunEon4KjtEucNyzzSTGnumFvXJGKzxN6xxK8GYyajzegqZ1)을 빼면 잔액 합계 **4,020,204.961017 USDGO**다. 두 ATA 실측값과 일치했다. 앞의 78건 뒤에 들어온 26건에는 99,995 후속 집금이 포함된다. 이 추가 거래의 신규 중계 주소 16곳은 입금 전 이력을 조사하지 않았다. 최종 두 계정 군에서 실행 실패 3건을 제외했다.

| 최종 소유자 | 수신 건수 | 수신 합계 | 재송금 | 최종 잔액 |
| --- | --- | --- | --- | --- |
| [`9AEoEkC7j…vfZ4w`](https://solscan.io/account/9AEoEkC7jw7iHEUZWePG8zLBg8ViVmsYG7GDBpnvfZ4w) | 51 | 2,050,401.006100 | 0 | 2,050,401.006100 |
| [`7egE1cj5N…vgUcs`](https://solscan.io/account/7egE1cj5NwWhakQgCNcLheQ6GvWGqGYswET3Er3vgUcs) | 53 | 1,969,812.244916 | 8.289999 | 1,969,803.954917 |

## POPCAT · 제3자 전송과 운영 서명 구분

SPL 민트의 발행·동결 권한은 모두 해제 상태였다. 기존 시드의 서명 거래에서 두 민트의 잔액 변화가 없었다. 직접 상대 [`2wFAjxped…RfxQB`](https://solscan.io/account/2wFAjxped3jJ3gN4RwPftrV7usYTHXvootTxn83RfxQB)의 [`HpnL3J6Vm…aZXGq`](https://solscan.io/account/HpnL3J6Vmr6TzWiKaTo3nX2uhUiZawD3jjz77Q6aZXGq)에는 공지 전 거래 2건이 있었다. 이전에도 2026-12-22 18:19:02 (T-211:08:46)의 서명이 있었다. 이 계정은 공지 직전 처음 활동한 계정으로 볼 수 없다.

| 시각 | 동작 | feePayer | 실제 서명자 | 판정 |
| --- | --- | --- | --- | --- |
| 2026-12-28 22:58:09 (T-62:29:39) | [3k7ECdZyS…uUKu4](https://solscan.io/tx/3k7ECdZyS876XBtimpjuMVJJN1gzYqBDkwRpEWGjaUixneX1hhmPTNLzh8QuoYF84dDu5nzMrG2W61xcd37uUKu4) · 7,421.47178052 수신 | [`E3Zykdiid…TPNuD`](https://solscan.io/account/E3Zykdiidunx392ExkESakoETXNuLGGxDVVMwvzTPNuD) | [`E3Zykdiid…TPNuD`](https://solscan.io/account/E3Zykdiidunx392ExkESakoETXNuLGGxDVVMwvzTPNuD) · [`F4Mkp2X7v…7G5iX`](https://solscan.io/account/F4Mkp2X7vB7vXXoFrsULvNYj48BLFpzqjMBJy757G5iX) | 기존 ATA. 신규 렌트 없음 |
| 2026-12-28 22:59:32 (T-62:28:16) | [5Th3H4jrp…WsgDu](https://solscan.io/tx/5Th3H4jrpTAZb4NYQb8U8hwSwhyiuxgdmCMLkYaARRC7mJ1beAKztCkEnBLvKKrDAGhMufEbLsg48DwXdpbWsgDu) · 83초 후 같은 양 전송 | [`2wFAjxped…RfxQB`](https://solscan.io/account/2wFAjxped3jJ3gN4RwPftrV7usYTHXvootTxn83RfxQB) | [`2wFAjxped…RfxQB`](https://solscan.io/account/2wFAjxped3jJ3gN4RwPftrV7usYTHXvootTxn83RfxQB) · [`9nUNwTjTZ…4nd8H`](https://solscan.io/account/9nUNwTjTZASbbK9cigF7WKbo16oQ97uDG5kb38j4nd8H) | 기존 5개 시드 서명 없음 |

기존 시드가 이 지갑에 보낸 자산은 다른 SPL이었다. 공지 전 7,421.47178052의 수신자 [`AC5RDfQFm…WjtW2`](https://solscan.io/account/AC5RDfQFmDS1deWZos921JfqscXdByf8BKHs5ACWjtW2)는 공지 직후 315.94871개를 [`C4KZpdSQK…SYeAe`](https://solscan.io/account/C4KZpdSQKnqD9F935jLrpyQfyNTocusCaxM5gEDSYeAe)에 보낸 주소와 같다. 두 거래에 동일한 9nUNwTjT… 서명도 있었다. 계정이 섞여 있어 동일 물량의 일부인지, 사전 준비였는지 미확인이다.

### 공지 뒤 두 종목에서 재사용된 중계 주소

| 시각 | 소유 주소 | POPCAT | feePayer | 서명자 | 렌트(lamports) | 근거 |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-31 14:14:59 (T+00:47:11) | [`AC5RDfQFm…WjtW2`](https://solscan.io/account/AC5RDfQFmDS1deWZos921JfqscXdByf8BKHs5ACWjtW2) → [`C4KZpdSQK…SYeAe`](https://solscan.io/account/C4KZpdSQKnqD9F935jLrpyQfyNTocusCaxM5gEDSYeAe) | 315.94871 | [`AC5RDfQFm…WjtW2`](https://solscan.io/account/AC5RDfQFmDS1deWZos921JfqscXdByf8BKHs5ACWjtW2) | [`AC5RDfQFm…WjtW2`](https://solscan.io/account/AC5RDfQFmDS1deWZos921JfqscXdByf8BKHs5ACWjtW2) + [`9nUNwTjTZ…4nd8H`](https://solscan.io/account/9nUNwTjTZASbbK9cigF7WKbo16oQ97uDG5kb38j4nd8H) | 754475 | [5MoBJWqCd…vpvLX](https://solscan.io/tx/5MoBJWqCdqZ4E2kUXEZUx1LiJkVoJ3ZqKhaw8en9bJCrjZV489BMGEPTkRM2mWebTKUJf6DHPBR7d2n7hwqvpvLX) |
| 2026-12-31 14:15:42 (T+00:47:54) | [`BmDYcavQw…RkPxA`](https://solscan.io/account/BmDYcavQw3hKZAvXQt5QMkj5dBtpmhCCGJkH26SRkPxA) → [`C4KZpdSQK…SYeAe`](https://solscan.io/account/C4KZpdSQKnqD9F935jLrpyQfyNTocusCaxM5gEDSYeAe) | 321.89 | [`APhyMCpYj…JjsY5`](https://solscan.io/account/APhyMCpYjQ9RdEBn8cs4ifyBXjxAS5JtM3wYpWMJjsY5) | [`APhyMCpYj…JjsY5`](https://solscan.io/account/APhyMCpYjQ9RdEBn8cs4ifyBXjxAS5JtM3wYpWMJjsY5) + [`BmDYcavQw…RkPxA`](https://solscan.io/account/BmDYcavQw3hKZAvXQt5QMkj5dBtpmhCCGJkH26SRkPxA) | 기존 계정 | [1jSiHqdtJ…uX3Sh](https://solscan.io/tx/1jSiHqdtJqbmmKH8rS2q5MiN5sSEDPCx2uvXtTcxVf7Ps9wN6UwaFbSRGKKKyQ4QegsHi6turPQuPDXYFHuX3Sh) |
| 2026-12-31 14:17:47 (T+00:49:59) | [`C4KZpdSQK…SYeAe`](https://solscan.io/account/C4KZpdSQKnqD9F935jLrpyQfyNTocusCaxM5gEDSYeAe) → [`2Y6deWqV1…yeZgq`](https://solscan.io/account/2Y6deWqV1WVa1EjXDa9RP5SKZmN1QmNjoSdoFXvyeZgq) | 637.83871 | [`8Ls1xgw2g…j2U6W`](https://solscan.io/account/8Ls1xgw2gDJC2EenQTzNMHMEZZEQmbaKkpLGuKyj2U6W) | [`8Ls1xgw2g…j2U6W`](https://solscan.io/account/8Ls1xgw2gDJC2EenQTzNMHMEZZEQmbaKkpLGuKyj2U6W) + [`C4KZpdSQK…SYeAe`](https://solscan.io/account/C4KZpdSQKnqD9F935jLrpyQfyNTocusCaxM5gEDSYeAe) | 754475 | [4oEWW3yuu…pX2so](https://solscan.io/tx/4oEWW3yuuPkkuTWaUN5KFGVAQKknd7UfxUFanY4QFrSX7TUqPbYBxhrFCQDhFtVsLjDXUUBQ3o1y7Q1q6CVpX2so) |
| 2026-12-31 14:18:21 (T+00:50:33) | [`2Y6deWqV1…yeZgq`](https://solscan.io/account/2Y6deWqV1WVa1EjXDa9RP5SKZmN1QmNjoSdoFXvyeZgq) → [`GJPKX2RNK…rdf2m`](https://solscan.io/account/GJPKX2RNKTvGcyZtZktuweXwbarwNM4e1S4TDFKrdf2m) | 1 | [`8Ls1xgw2g…j2U6W`](https://solscan.io/account/8Ls1xgw2gDJC2EenQTzNMHMEZZEQmbaKkpLGuKyj2U6W) | [`8Ls1xgw2g…j2U6W`](https://solscan.io/account/8Ls1xgw2gDJC2EenQTzNMHMEZZEQmbaKkpLGuKyj2U6W) + [`2Y6deWqV1…yeZgq`](https://solscan.io/account/2Y6deWqV1WVa1EjXDa9RP5SKZmN1QmNjoSdoFXvyeZgq) | 754475 | [2pGL1ETUs…7Juuj](https://solscan.io/tx/2pGL1ETUsBrFiSLtcaaXE3qB6uF92wGBzcLqDPcYvUDgA9xE6UttUbdAyVhHsMzk7LtNo6iH1PqUQYCv7kZ7Juuj) |

외부에서 315.94871 + 321.89 = 637.83871개가 유입됐다. 최초 중계 ATA 생성 렌트는 외부 송신자가 부담했다. 125초 뒤 공통 지급원 [`8Ls1xgw2g…j2U6W`](https://solscan.io/account/8Ls1xgw2gDJC2EenQTzNMHMEZZEQmbaKkpLGuKyj2U6W)과 [`C4KZpdSQK…SYeAe`](https://solscan.io/account/C4KZpdSQKnqD9F935jLrpyQfyNTocusCaxM5gEDSYeAe)가 서명해 전량을 옮겼다. 34초 후 1개를 다른 ATA에 보냈다. 두 목적지 ATA의 실제 렌트 지급원은 모두 [`8Ls1xgw2g…j2U6W`](https://solscan.io/account/8Ls1xgw2gDJC2EenQTzNMHMEZZEQmbaKkpLGuKyj2U6W)였다. 2026-12-31 14:25:49 (T+00:58:01)에 중계 0, 1차 636.83871, 2차 1개로 잔액을 확인했다. 정수 합산·테스트 선행 패턴은 성립하지 않는다.

창 밖 보조 근거로 2026-10-29 00:16:09 (T-1525:11:39)에 [`CuCApcakp…DeMfy`](https://solscan.io/account/CuCApcakpKR5c2a2JnqYqmiKBNeiDhx2R6QccX4DeMfy)이 두 소유 주소에 각 0.009895 SOL을 선지급했다. [5gq8pznFT…vDxPY](https://solscan.io/tx/5gq8pznFTY7TcCgXqRktrwBc2QGCbVbLut3pMHkQrMLu8oJaECiNxUnV4rJM4apDiboFTEg6616nBJwy2yMvDxPY) · [2Fdof7wgz…gYGee](https://solscan.io/tx/2Fdof7wgzjhGVjdnzZv6xqMcvtv778uGs3eAivJa4jAd3kFFfSHvt6f1DNYPJmZ9T7xwN5Moixhthy9yjV6gYGee) · [4ReczdXkP…H3Sm1](https://solscan.io/tx/4ReczdXkPnZWBLB4bR6giPTSzECD55fxDAMnLcHguXKvAeQz87rYVq4Pxmj1PA7ahUqALCBZw4R4aLZDuGuH3Sm1). USDGO의 두 주소와 동일한 SOL 금액·두 주소 간 소액 이동을 관측했다. 당시 특정 민트의 상장 준비까지 추론할 수 없다.

| 기존 Solana 시드 | 구간 성공 서명 | 본문 확보 | 본인 서명 | 본인 수수료 지급 | 목표 ATA 이력(2종) |
| --- | --- | --- | --- | --- | --- |
| [`7mhcgF1DV…hSRc5`](https://solscan.io/account/7mhcgF1DVsj5iv4CxZDgp51H6MBBwqamsH1KnqXhSRc5) | 25 | 25 | 4 | 4 | 0 |
| [`3TfW6c781…JkdNp`](https://solscan.io/account/3TfW6c781P6H63o4csMQ8tXyMUanCJNzcDwZZuBJkdNp) | 99 | 98 | 98 | 0 | 0 |
| [`9CquxxpHZ…AKYPk`](https://solscan.io/account/9CquxxpHZakMyttrqwKPTNwRqRoJ4xNPm2ZsVwAAKYPk) | 43 | 43 | 21 | 0 | 0 |
| [`8N2ssXZGJ…xwNnS`](https://solscan.io/account/8N2ssXZGJbvVLszanERuCJpLZd2nuADgpZwLkDDxwNnS) | 21 | 21 | 1 | 1 | 0 |
| [`555oNTKdR…p3ZFB`](https://solscan.io/account/555oNTKdRECgyLn8fBvySoN6hXMCszFq1Y4oea9p3ZFB) | 6 | 6 | 1 | 1 | 0 |

직접 SOL·SPL 송수신 상대 67곳의 표준 ATA 134개를 토큰 프로그램별로 산출해 상태와 이력을 조사했다. 과거 활동이 있는 ATA는 3개, 조사 구간 활동은 1개였다. 상대방 명의의 비표준 임의 토큰 계정까지 모든 과거 이력을 보증할 수 없다. 11개 공동 지급원 중 직접 상대와 겹치지 않는 주소의 18개 ATA도 별도 대조했다.

추가로 두 번째 목적지가 [181.236184](https://solscan.io/tx/3LnMCdws6KvKS6L5mFK2Tczax3yn7YncH5b2SBBCCmVixZdht9B64Uh8278e7pj7pMXnm2DcRVoqnBcdbGDfpEdR)와 [544.5491097](https://solscan.io/tx/2pLhUJKpv4RknL3o9vStGqghhHAXTtCN56QcKqLbEuhMyReDWUi6DtnDM2L6KBZCcyUo6syHejfkYQiVCtgRSXk8)를 받고, 첫 목적지가 [607.83871 재송금](https://solscan.io/tx/4YjRDTZPVLX1k5TbZ44UYZE9mj3qTGa73d7nKDncDpaUrGrUitRNBwvhh2YyTQRD8J65iYf3LnHvQsfFhzXtuENY)을 실행했다. 2026-12-31 14:34:57 (T+01:07:09)의 두 잔액은 각각 29개와 726.7852937개로 합계 **755.7852937 POPCAT**이다. 1개의 내부 이동은 중복 집계하지 않았다.

## TURBO · 기존 가스비 수신 주소 재사용

콜드·메인·보조 4곳, 가스 송금원 2곳, 운영 출금 풀 39곳과 원본 JSON의 키 42개(공통 37개)를 합치면 48곳이다. Gas CSV 3,020곳과 이벤트 2곳을 더해 중복을 없애면 3,068곳이다. DB의 ETH 주소 190곳도 비교했다. 공지 전 직접 관련 Transfer는 **0건**이었다. #26748015(2026-12-31 13:55:23 (T+00:27:35))에서 3,068개 balanceOf 값은 전부 0이었다.

| 공식 계약 구간 | Transfer | 고유 Tx | 수신처 | 1~1,000 | 후속 >1,000 조합 | 합계 1만 배수 | T3 매칭 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 공지 전 72h | 1105 | 875 | 399 | 55 | 24 | 0 | 0 |
| 공지 후 | 786 | 693 | 182 | 5 | 0 | 0 | 0 |
| 전체 | 1891 | 1568 | 538 | 60 | 24 | 0 | 0 |

monitor.reverse.find_pairs에 18자리 원시 수량을 넣었다. 송수신 주소 쌍이 동일한 서로 다른 거래를 비교했다. 사전 제외 목록과 주소 별칭은 비웠다. 공지 전 24조합의 최대 후속 수량은 6,395,121.821595개다. 관측 단가 적용 시 약 3,053.67 USD다. 당시 단가는 미확인이지만 30,000 USD 제한을 풀어도 1만 배수는 0이다. 창 이전 소액 입금은 포함하지 않았다.

### 실제 집금 검증

| 중계 주소 | 첫 입금 | 수량 | ETH 가스 지급 | 집금 | 지연 | 근거 |
| --- | --- | --- | --- | --- | --- | --- |
| [`0xa9c84e9…a32b3`](https://etherscan.io/address/0xa9c84e922472640b0119ff99671485b44f5a32b3) | 2026-12-31 14:00:59 (T+00:33:11) | 19,576.922 | 2026-12-31 14:04:23 (T+00:36:35) · 0.000055 | 2026-12-31 14:05:11 (T+00:37:23) | 48초 | [입금](https://etherscan.io/tx/0xb21f69d83e4e8272eb147ca71f345398aef665a5e95d6002436dbf8de1490441) · [가스](https://etherscan.io/tx/0xed50afa0af703f8fe6a66b0aca9702c09ba514993a47505c7b830607db891504) · [집금](https://etherscan.io/tx/0x183993a8529e1e39d171e322664ed037d98184adf62301257dfdab7bd7645ed7) |
| [`0x4ae78a3…5edd2`](https://etherscan.io/address/0x4ae78a36fccb9a46d3e71c36570545a10325edd2) | 2026-12-31 14:10:11 (T+00:42:23) | 10,289 | 2026-12-31 14:21:11 (T+00:53:23) · 0.000055 | 2026-12-31 14:22:23 (T+00:54:35) | 72초 | [입금](https://etherscan.io/tx/0x671a608453d3aa1479468013119ad73f911964bdbb3738ed8830897045b1460c) · [가스](https://etherscan.io/tx/0x9c677aecd2d1d723df4efe85cfe65917bf9c4c1de2a0a14c0a7655b0e8ffef37) · [집금](https://etherscan.io/tx/0x342e5fc5c9195b2c4df800f5b2c39f48dd12486dd937b1f945a722ca7dfb7619) |
| [`0xc20b57f…5f9b4`](https://etherscan.io/address/0xc20b57f68e8111cc68bbf5e473aeca8298e5f9b4) | 2026-12-31 14:17:59 (T+00:50:11) | 474,433.379 | 2026-12-31 14:26:23 (T+00:58:35) · 0.000055 | 2026-12-31 14:27:35 (T+00:59:47) | 72초 | [입금](https://etherscan.io/tx/0x7b3938b5cceeb351699a5cc3052eb348cf8ea4c6c94e00f861ab919de0506bf8) · [가스](https://etherscan.io/tx/0xefadb7e2bab5ebbc4ac575470a3e71c6460507ac2f1589488cf8c4e0e595de20) · [집금](https://etherscan.io/tx/0xdc28e3487a1cdba4a501d79050b1b0bc2349a2e4746cca42d39b7cab9080d686) |
| [`0x81f9ae4…1eb54`](https://etherscan.io/address/0x81f9ae45d7922d45a0126d373c3cf9924981eb54) | 2026-12-31 14:15:35 (T+00:47:47) | 304,282.7 | 2026-12-31 14:26:23 (T+00:58:35) · 0.000055 | 2026-12-31 14:27:35 (T+00:59:47) | 72초 | [입금](https://etherscan.io/tx/0x3b2949dc79f1474ba309fd1ba1de17f018097c8e5fc547ec734709bc254e6021) · [가스](https://etherscan.io/tx/0x6a8713e1a42c03b2c406214d1b9a2bd80c4e210a519e7513907d7904fdc733c2) · [집금](https://etherscan.io/tx/0xb5203e0bd54a56c191e66203926973e13b7ac9d133927d2c40a49c9552e48a71) |
| [`0xda3be7f…86b19`](https://etherscan.io/address/0xda3be7fa05b4acad5be726ea6a4918e955886b19) | 2026-12-31 14:21:47 (T+00:53:59) | 3,507,541 | 2026-12-31 14:31:59 (T+01:04:11) · 0.000055 | 2026-12-31 14:33:23 (T+01:05:35) | 84초 | [입금](https://etherscan.io/tx/0x8edd58ea6405432663a48da33c8ed0516b7f59581c9cde444a93a3f78c5b1f5f) · [가스](https://etherscan.io/tx/0xf70d28b5d4f60c204d1088784a55ca7c227cf6cc909332852607b79bf7fb3b7d) · [집금](https://etherscan.io/tx/0x91ac634437714758571fa377f4342c2e30d92737cea44382158f0ce179e6af51) |
| [`0xe471295…42e33`](https://etherscan.io/address/0xe471295c8f5f854c62af28cef71ae9d098842e33) | 2026-12-31 14:20:59 (T+00:53:11) | 69,204.245 | 2026-12-31 14:31:59 (T+01:04:11) · 0.000055 | 2026-12-31 14:33:23 (T+01:05:35) | 84초 | [입금](https://etherscan.io/tx/0x662a78cf41f689eea183c6a32e98432e7a3acbc68b627b426c0adb7e535d2473) · [가스](https://etherscan.io/tx/0x082b41e67b269f4ed57b813ce9055a7edec78db076bee430698f42d10008257f) · [집금](https://etherscan.io/tx/0xbf8a14908ffbd096cd26ea2da46f30dda104314b47b353a98b22614ff83a0545) |

처음 두 입금 주소 모두 [`0x7b2d254…bd315`](https://etherscan.io/address/0x7b2d254053c29042e0800a7f431f0c63820bd315)에서 0.000055 ETH를 받고 [`0x96ec6b5…f9585`](https://etherscan.io/address/0x96ec6b5f71588a0e05b06b69f07705b9e56f9585)로 전량을 보냈다. [`0xa9c84e9…a32b3`](https://etherscan.io/address/0xa9c84e922472640b0119ff99671485b44f5a32b3)는 원본 CSV에 BSC만 등재돼 있었다. 체인별로 제한했다면 첫 집금을 놓칠 수 있었다. 48초 건은 10~60초 규칙에 들어오며 72초 건은 바깥이다. 두 거래 모두 ERC-20 transfer를 호출했다.

[출금 풀의 ETH 이체](https://etherscan.io/tx/0xb9c8ddc1bde2939a6e7326e186dcddc92f9dac394a1086eeddc7d9a5202ed08a)가 2026-12-31 13:42:59 (T+00:15:11)에 먼저 있었다. [`0xc06a136…9b0d3`](https://etherscan.io/address/0xc06a136014f574d3e3bedf436958f0eae019b0d3)에서 0.299809708108266 ETH를 받은 집금 주소는 직전 블록에서 코드가 없고 nonce=1이었다. 1홉 저활동 주소로 포착할 수 있는 **공지 후** 사례다. 2026-12-31 14:24:35 (T+00:56:47)에 [17,576.922 재송금](https://etherscan.io/tx/0x447e72a721accb0c0e760c67991519978d1224a96fc3a7b201d9a0af89294ac7)이 이어졌다. 수신처 [`0xa19e004…415e6`](https://etherscan.io/address/0xa19e004e50d83cadb992afefd019aa87e78415e6)의 직전 nonce=14, 코드 없음까지 확인했다. 수신처의 귀속과 용도는 미확인이다.

첫 중계 잔액은 #26748041의 0에서 #26748042의 19,576.922로 늘고 #26748063에서 다시 0이 됐다. 이때 집금처가 19,576.922를 받았다. 중간 대조 블록 #26748160에서 두 번째 입금과 재송금까지 합치면 19,576.922 + 10,289 − 17,576.922 = **12,289 TURBO**다. 해당 블록의 balanceOf와 일치한다.

| 주소 | 원본 구분 | 잔액 · #26748210 | 첫 접점 |
| --- | --- | --- | --- |
| [`0x073778f…d4dc2`](https://etherscan.io/address/0x073778f1f9960b697a79fcd9e0069ca8165d4dc2) | Gas CSV | 미확인 | [0x56373d2…067c0](https://etherscan.io/tx/0x56373d212b91b6a29159fdd9149b57155be85acb778a9f4d2070d5f4e7d067c0) |
| [`0x4ae78a3…5edd2`](https://etherscan.io/address/0x4ae78a36fccb9a46d3e71c36570545a10325edd2) | Gas CSV | 0 | [0x671a608…1460c](https://etherscan.io/tx/0x671a608453d3aa1479468013119ad73f911964bdbb3738ed8830897045b1460c) |
| [`0xa9c84e9…a32b3`](https://etherscan.io/address/0xa9c84e922472640b0119ff99671485b44f5a32b3) | Gas CSV | 0 | [0xb21f69d…90441](https://etherscan.io/tx/0xb21f69d83e4e8272eb147ca71f345398aef665a5e95d6002436dbf8de1490441) |
| [`0xc20b57f…5f9b4`](https://etherscan.io/address/0xc20b57f68e8111cc68bbf5e473aeca8298e5f9b4) | Gas CSV | 0 | [0x7b3938b…06bf8](https://etherscan.io/tx/0x7b3938b5cceeb351699a5cc3052eb348cf8ea4c6c94e00f861ab919de0506bf8) |
| [`0xd62555a…12d97`](https://etherscan.io/address/0xd62555ab18ea8fa8566eea8e117b9e3ee4212d97) | Gas CSV | 미확인 | [0x84bd2aa…f3613](https://etherscan.io/tx/0x84bd2aa7053be73e0eccf43a2438c0c0fde7e1d0a4424e525f8ab8a43f0f3613) |
| [`0xda3be7f…86b19`](https://etherscan.io/address/0xda3be7fa05b4acad5be726ea6a4918e955886b19) | Gas CSV | 0 | [0x8edd58e…b1f5f](https://etherscan.io/tx/0x8edd58ea6405432663a48da33c8ed0516b7f59581c9cde444a93a3f78c5b1f5f) |
| [`0xe471295…42e33`](https://etherscan.io/address/0xe471295c8f5f854c62af28cef71ae9d098842e33) | Gas CSV | 0 | [0x662a78c…d2473](https://etherscan.io/tx/0x662a78cf41f689eea183c6a32e98432e7a3acbc68b627b426c0adb7e535d2473) |
| [`0x96ec6b5…f9585`](https://etherscan.io/address/0x96ec6b5f71588a0e05b06b69f07705b9e56f9585) | 신규 집금 | 4,367,750.324 | [0x183993a…45ed7](https://etherscan.io/tx/0x183993a8529e1e39d171e322664ed037d98184adf62301257dfdab7bd7645ed7) |
| [`0xa19e004…415e6`](https://etherscan.io/address/0xa19e004e50d83cadb992afefd019aa87e78415e6) | 후속 수신 | 17,576.922 | [0x447e72a…94ac7](https://etherscan.io/tx/0x447e72a721accb0c0e760c67991519978d1224a96fc3a7b201d9a0af89294ac7) |

새로운 중계 [`0x81f9ae4…1eb54`](https://etherscan.io/address/0x81f9ae45d7922d45a0126d373c3cf9924981eb54)가 같은 지급원에서 0.000055 ETH를 받고 72초 후 304,282.7개를 같은 주소로 보냈다. 처음 5개 CSV 접점과 이 주소에서 6건의 집금이 확인됐다. 지연 분포는 48초 1건, 72초 3건, 84초 2건이다. #26748160 이후 네 건이 추가돼 집금처 잔액은 #26748210에서 **4,367,750.324 TURBO**다. 첫 집금만 최종 확정 블록 #26748122 안에 있다. 나머지 5건과 17,576.922 이전은 잠정치다.

기존 주소 중 0xd62555…의 추가 유입은 25,000,000 + 15,000,000 + 9,000,000 + 997,152 = 49,997,152개, 0x073778…는 22,421.942개였다. 자동 승인 검토에서 30,000 CU 초과 우려로 추가 잔액 조회를 차단했다. 이 두 곳과 새 중계 0x81f9ae…의 최종 잔액은 미확인으로 남겼다. 최종 집금처의 누적 수신량은 4,385,327.246개다.

### 반례와 6홉 가지치기

[`0x6473610…ff91c`](https://etherscan.io/address/0x647361050f6fef5c9265854319567d6a46dff91c)는 2026-12-31 13:28:59 (T+00:01:11)부터 31곳에서 94회, 총 483,502,576.70019334개를 받았다. [`0x03599a2…01865`](https://etherscan.io/address/0x03599a2429871e6be1b154fb9c24691f9d301865)의 0.001 ETH 뒤 36초 만에 이곳으로 보낸 사례도 4건이다. [가스](https://etherscan.io/tx/0xf8d306f2e413ca36384e029bb2dc9c17fad4b3d8afdbb0d1c7884ade27e5d769) · [전송](https://etherscan.io/tx/0xfd284f8a32b9975670abe03e09ac0709feab6db102c20f04ff90b792b629dea6). 기존 지급원·집금 경로와 연결되지 않아 별도 집단으로 보류했다. 거래량이나 시차만으로 귀속시키면 이 사례를 잘못 편입할 수 있다.

초기 #26726435~26748015에서 48곳의 외부 ETH 송금을 11,922행 받아 영수증으로 중복을 정리했다. 가스원을 뺀 외부 목적지 198곳 중 132곳은 첫 유입 직전 nonce를 조회했다. 공지 전 TURBO 수신자와 직접 겹친 [`0xfc9161b…ac262`](https://etherscan.io/address/0xfc9161b99a3b0691477e12737163d007600ac262)·[`0x690c3ee…191cc`](https://etherscan.io/address/0x690c3eebf6ee237f00fc96f9766282f096c191cc)의 nonce는 각각 66,454와 756,230으로 저활동 기준 50 초과였다.

| 홉 | 경로 후보(주소) | 저활동·코드 없음(주소) | 공지 전 TURBO 수신과 교집합 |
| --- | --- | --- | --- |
| 1 | 198 | 83 | 0 |
| 2 | 30 | 17 | 0 |
| 3 | 9 | 3 | 0 |
| 4 | 1 | 1 | 0 |
| 5 | 1 | 0 | 0 |
| 6 | 0 | 0 | 0 |

네이티브 수신 뒤 24시간 내 후속 외부 전송 1~2건의 합이 수신액 80~100%이면 다음 홉으로 진행했다. 같은 블록 내 순서, 내부 호출, 타 체인 우회와 창 이전 기원은 미확인이다. 직접 외부 목적지 중 66곳은 초기 nonce 미조회다. 별도 SQD 보강은 #26735806~26737466까지로 이후 529가 발생했다. 최대 6홉을 설정했으나 5홉 후보부터 저활동 조건 통과가 확인되지 않았다. 모든 경로의 부재를 뜻하지 않는다.

0.12 ETH 지급 뒤 0x03f54240…로 잔액을 돌린 사례는 [0xde8038c…bc947](https://etherscan.io/tx/0x69637e529fa10615ec7f0e450311e9bda09d02aa88741565df0537a19fe3f9cd) → [144초 후 회수](https://etherscan.io/tx/0xbe8745aac972b9a05ea88fff1a75de4182772c02bbab0dd5841871384965aa8f), [0x9c844df…dcca7](https://etherscan.io/tx/0xe3bb94a52ea8c3c6c415ecc502782ac42928cc8b0d6a74d10177b3f22bc8eb54) → [240초 후 회수](https://etherscan.io/tx/0x29267ce3bf4c37392e81cbaef03907ffb554f2db90666f9d50d3a1168212bfd0)이다. TURBO 접점이 없어 반환 대조군으로만 남겼다. 원송신자 복귀 사유까지 단정하지 않았다.

## 업비트 API와 정적 자산

| 지갑 조회 KST | 상태 관측 | 마켓 조회 KST | 마켓 코드 |
| --- | --- | --- | --- |
| 2026-12-31 13:55:43 (T+00:27:55) | USDGO deposit_only | 2026-12-31 13:55:43 (T+00:27:55) | 없음 |
| 2026-12-31 13:59:25 (T+00:31:37) | USDGO deposit_only | 2026-12-31 13:59:25 (T+00:31:37) | 없음 |
| 2026-12-31 14:08:27 (T+00:40:39) | USDGO deposit_only | 2026-12-31 14:08:27 (T+00:40:39) | 없음 |
| 2026-12-31 14:17:01 (T+00:49:13) | TURBO deposit_only, USDGO deposit_only | 2026-12-31 14:17:01 (T+00:49:13) | USDT-USDGO, KRW-USDGO, BTC-USDGO |
| 2026-12-31 14:25:07 (T+00:57:19) | TURBO deposit_only, USDGO deposit_only, POPCAT deposit_only | 2026-12-31 14:25:07 (T+00:57:19) | USDT-USDGO, KRW-USDGO, BTC-USDGO |
| 2026-12-31 14:28:30 (T+01:00:42) | TURBO working, USDGO working, POPCAT deposit_only | 2026-12-31 14:28:30 (T+01:00:42) | USDT-USDGO, KRW-USDGO, BTC-USDGO |
| 2026-12-31 14:35:00 (T+01:07:12) | TURBO working, USDGO working, POPCAT working | 2026-12-31 14:34:59 (T+01:07:11) | USDT-USDGO, KRW-USDGO, BTC-USDGO |

14:25:07(T+00:57:19)에 세 종목 모두 입금 전용이었고 14:28:30(T+01:00:42)에 USDGO·TURBO, 14:35:00(T+01:07:12)에는 세 종목 모두 working이었다. 입금 전용 전환의 최초 초 단위 시각은 미확인이다. 직전과 다음 관측 사이로만 좁힐 수 있다. 거래지원 예정 시각의 실제 체결 여부는 조사 범위 밖이다.

| 공식 URL | 조회 KST | HTTP | Last-Modified KST | 공지 대비 | ETag | Content-Length |
| --- | --- | --- | --- | --- | --- | --- |
| [notice](https://api-manager.upbit.com/api/v1/announcements/6957?os=web) | 2026-12-31 14:34:59 (T+01:07:11) | 200 | 미제공 | 산출 불가 | W/"03744dc0e15bfa7d45ab6cbc199748774" | 미제공 |
| [market](https://api.upbit.com/v1/market/all?isDetails=true) | 2026-12-31 14:34:59 (T+01:07:11) | 200 | 미제공 | 산출 불가 | W/"0eb51db1d585284660bede37fddc549e8" | 미제공 |
| [wallet](https://ccx.upbit.com/api/v1/status/wallet) | 2026-12-31 14:35:00 (T+01:07:12) | 200 | 미제공 | 산출 불가 | 미제공 | 미제공 |
| [net](https://ccx.upbit.com/api/v1/status/network/wallet) | 2026-12-31 14:35:00 (T+01:07:12) | 200 | 미제공 | 산출 불가 | 미제공 | 미제공 |
| [logo.USDGO](https://static.upbit.com/logos/USDGO.png) | 2026-12-31 13:55:44 (T+00:27:56) | 200 | 2026-12-31 13:44:58 | T+00:17:10 | "0c74ac13223e0b676e4b2a3c1f149793" | 15037 |
| [logo.POPCAT](https://static.upbit.com/logos/POPCAT.png) | 2026-12-31 13:55:45 (T+00:27:57) | 200 | 2026-12-31 13:44:58 | T+00:17:10 | "a82ebd4771cac182cfdaf8e4da7b5384" | 85373 |
| [logo.TURBO](https://static.upbit.com/logos/TURBO.png) | 2026-12-31 13:55:46 (T+00:27:58) | 200 | 2026-12-31 13:44:58 | T+00:17:10 | "389a599d3f4e91d2bf04cac6073a3814" | 472811 |
| [whitepaper.USDGO](https://static.upbit.com/whitepaper/ko/USDGO.pdf) | 2026-12-31 13:57:57 (T+00:30:09) | 200 | 2026-12-31 13:54:33 | T+00:26:45 | W/"fb8195d28695a167c9b4bec67a0f2dfc" | 미제공 |
| [whitepaper.POPCAT](https://static.upbit.com/whitepaper/ko/POPCAT.pdf) | 2026-12-31 13:57:58 (T+00:30:10) | 403 | 미확인 | 산출 불가 | 미제공 | 미제공 |
| [whitepaper.TURBO](https://static.upbit.com/whitepaper/ko/TURBO.pdf) | 2026-12-31 13:59:21 (T+00:31:33) | 403 | 미확인 | 산출 불가 | 미제공 | 미제공 |

상태 API의 작업 시각은 응답을 수집한 때다. status/network/wallet에서도 14:25:08(T+00:57:20)과 14:28:31(T+01:00:43)의 동일한 종목별 상태를 확인했다. 표의 Content-Length는 응답 헤더 기준 바이트 수다.

세 로고 모두 공지보다 **17분 10초 늦었다**. USDGO 한국어 PDF도 **26분 45초 늦었다**. 이번 버전의 수정 시각에서 공지 전 신호는 0/4다. HTTP Last-Modified는 최초 공개 시각을 증명하지 않는다. POPCAT·TURBO PDF의 403은 자료 존재 여부를 판단할 근거가 되지 않는다. 헤더에 없는 길이를 다운로드 크기로 채우지 않았다.

## Track 1~4 재현 결과

| 대상 | Track 1 · 직접 시드 | Track 2 · 운영 경로 | Track 3 · 역방향 | Track 4 · 직전 실행 |
| --- | --- | --- | --- | --- |
| USDGO | 5개 소유 주소의 ATA 이력 없음 | 공동 지급원에서 새 계정 2곳으로 연결 | 발행 10 + 59,990은 EVM Transfer 규칙 밖 | 120위 내 없음. 7개 거래소·Alpha 원천에 기호 없음 |
| POPCAT | 기존 지갑은 흔적 없음 | 공통 지급원과 USDGO 중계 지갑 재사용 | Solana 미지원. 315.94871 + 321.89는 정수 아님 | 50위 70점. Alpha에 정확한 민트 존재, EVM 계약 미확인으로 탈락 |
| TURBO | 공지 전 0건, 공지 후 기존 주소 7곳 | 출금 풀에서 새 집금처로 1홉 | 소액 55건, 정수 합산 0쌍 | 82위 58점. 우선 편입 60점 미달 |

운영 DB를 읽기 전용으로 조회했다. T4 1차 완료 2026-12-31 12:55:10 (T-00:32:38)에 POPCAT 61위·60점, TURBO 67위·58점이었다. 2차는 2026-12-31 12:56:50 (T-00:30:58)에 시작해 2026-12-31 13:02:20 (T-00:25:28)에 끝났다. POPCAT은 빗썸·코인원·Binance 선물·Bybit·Alpha, TURBO는 빗썸·Binance 현물·선물·OKX 노출을 반영했다. 감시 대상을 고르는 점수다. 실제 상장 경보가 나갔다는 근거는 없다. T3 결과는 과거 재생이다.

## 신규 시드 후보와 보류

거래소의 공식 소유 확인 자료는 확보하지 못했다. 공동 서명·수수료·렌트·전액 이동을 함께 만족하는 계정을 우선 검토 대상으로 뒀다. [주소 CSV](postmortem_discovered_wallets_20261231.csv)에 총 105곳을 실었다. 중계 주소와 보류도 포함한다. 운영 DB에 등록하지 않았다.

| 체인 | 주소 | 역할 | 판정 | 근거 |
| --- | --- | --- | --- | --- |
| Ethereum | 0x96ec6b5f71588a0e05b06b69f07705b9e56f9585 | 집금 목적지 | 강한 연관 | [0x183993a…45ed7](https://etherscan.io/tx/0x183993a8529e1e39d171e322664ed037d98184adf62301257dfdab7bd7645ed7) |
| Ethereum | 0x81f9ae45d7922d45a0126d373c3cf9924981eb54 | 입금 중계 | 연관 후보 | [0xb5203e0…48a71](https://etherscan.io/tx/0xb5203e0bd54a56c191e66203926973e13b7ac9d133927d2c40a49c9552e48a71) |
| Ethereum | 0x647361050f6fef5c9265854319567d6a46dff91c | 집중 유입 | 귀속 보류 | [0xfc965dd…71d91](https://etherscan.io/tx/0xfc965dd55fa140f6da7c71c1f0617ee173d1609d4df4c3aa84258ade46571d91) |
| Ethereum | 0x03599a2429871e6be1b154fb9c24691f9d301865 | 가스 송금원 | 귀속 보류 | [0xf8d306f…5d769](https://etherscan.io/tx/0xf8d306f2e413ca36384e029bb2dc9c17fad4b3d8afdbb0d1c7884ade27e5d769) |
| Solana | 7egE1cj5NwWhakQgCNcLheQ6GvWGqGYswET3Er3vgUcs | 집금 소유 주소 | 강한 연관 | [44NMfKn1S…EahhV](https://solscan.io/tx/44NMfKn1SqQAaChnRk4P6kxFywYmdA4urZ26d1oCV99ZA1bYqXo6TePaLXz3PAyEiuMAFccLRmVie4m2817EahhV) |
| Solana | 9AEoEkC7jw7iHEUZWePG8zLBg8ViVmsYG7GDBpnvfZ4w | 집금 소유 주소 | 강한 연관 | [474LDvEx2…Q1UCr](https://solscan.io/tx/474LDvEx2AH36RmguPHJ2tBSZDQcvyojQz155r3C5TBXBnTn7smw9t4F9uovgmAVqLcpHz6h2Frxvrp5t9JQ1UCr) |
| Solana | 2Jw5hGHsfU7B62mcD4KnASKGD1WJHQufR1LAM17QqHHV | 공동 서명 수수료 지급원 | 강한 연관 | [4CbcA5cEP…bzZyQ](https://solscan.io/tx/4CbcA5cEPQACDd5MdF6QgerkRLXRvvvLicR7pzv9dMMgWhuj6oxuMGiQAG1Fogm2DXwDeSgq5eJb7ryJfxhbzZyQ) |
| Solana | 8Ls1xgw2gDJC2EenQTzNMHMEZZEQmbaKkpLGuKyj2U6W | 공동 서명 수수료 지급원 | 강한 연관 | [466MFGVG6…ZDCEj](https://solscan.io/tx/466MFGVG6eB9caDBxWngRrgAwEnhJfgutuGFXVAMBREEGQzFbfkqeonhngUhP48xA54APDL8c5odyoWuJz7ZDCEj) |
| Solana | C4KZpdSQKnqD9F935jLrpyQfyNTocusCaxM5gEDSYeAe | 입금 중계 소유 주소 | 강한 연관 | [44NMfKn1S…EahhV](https://solscan.io/tx/44NMfKn1SqQAaChnRk4P6kxFywYmdA4urZ26d1oCV99ZA1bYqXo6TePaLXz3PAyEiuMAFccLRmVie4m2817EahhV) |
| Ethereum | 0xa19e004e50d83cadb992afefd019aa87e78415e6 | 집금 후속 수신 | 귀속 보류 | [0x447e72a…94ac7](https://etherscan.io/tx/0x447e72a721accb0c0e760c67991519978d1224a96fc3a7b201d9a0af89294ac7) |
| Solana | 2Y6deWqV1WVa1EjXDa9RP5SKZmN1QmNjoSdoFXvyeZgq | 첫 집금 | 강한 연관 | [4oEWW3yuu…pX2so](https://solscan.io/tx/4oEWW3yuuPkkuTWaUN5KFGVAQKknd7UfxUFanY4QFrSX7TUqPbYBxhrFCQDhFtVsLjDXUUBQ3o1y7Q1q6CVpX2so) |
| Solana | GJPKX2RNKTvGcyZtZktuweXwbarwNM4e1S4TDFKrdf2m | 소액 후속 수신 | 강한 연관 | [2pGL1ETUs…7Juuj](https://solscan.io/tx/2pGL1ETUsBrFiSLtcaaXE3qB6uF92wGBzcLqDPcYvUDgA9xE6UttUbdAyVhHsMzk7LtNo6iH1PqUQYCv7kZ7Juuj) |
| Solana | 6GGuLygLcGiE6pNJ8KoJTU78qhxHkiEjqQ1jMcaBJivC | 집금 후속 수신 | 귀속 보류 | [3fkss7Gn4…egqZ1](https://solscan.io/tx/3fkss7Gn4F3o9oi3Dvvh5PDhPQ1HDq4ccqzV4U5eVunEon4KjtEucNyzzSTGnumFvXJGKzxN6xxK8GYyajzegqZ1) |
| Solana | FUugSUNQjBJp4Bv1rTuNFE62xN94Vw9z8pgoCjy7Ri1v | 집금 후속 수신 | 귀속 보류 | [4YjRDTZPV…tuENY](https://solscan.io/tx/4YjRDTZPVLX1k5TbZ44UYZE9mj3qTGa73d7nKDncDpaUrGrUitRNBwvhh2YyTQRD8J65iYf3LnHvQsfFhzXtuENY) |

추가 검토용 가스비 출처 [`CuCApcakp…DeMfy`](https://solscan.io/account/CuCApcakpKR5c2a2JnqYqmiKBNeiDhx2R6QccX4DeMfy)는 창 밖 공동 선충전으로만 연결됐다. [5gq8pznFT…vDxPY](https://solscan.io/tx/5gq8pznFTY7TcCgXqRktrwBc2QGCbVbLut3pMHkQrMLu8oJaECiNxUnV4rJM4apDiboFTEg6616nBJwy2yMvDxPY) · [2Fdof7wgz…gYGee](https://solscan.io/tx/2Fdof7wgzjhGVjdnzZv6xqMcvtv778uGs3eAivJa4jAd3kFFfSHvt6f1DNYPJmZ9T7xwN5Moixhthy9yjV6gYGee). 72시간 내 새 시드로 세지 않았다. ETH의 신규 중계 [`0x81f9ae4…1eb54`](https://etherscan.io/address/0x81f9ae45d7922d45a0126d373c3cf9924981eb54)는 72초 지급 지연으로 연관 후보에 넣었다.

나머지 수수료 지급원은 [`GM7wXBo9b…areYn`](https://solscan.io/account/GM7wXBo9bYHRqFnAHrE81hZzrE7B51C6ox2GQzKareYn) 14건, [`Eu617mGNN…nUvx9`](https://solscan.io/account/Eu617mGNNFKuWCt6uw6NkMYZcCrJABS43fRsaSGnUvx9) 12건, [`GEX3jEnPL…zVeKs`](https://solscan.io/account/GEX3jEnPL3VZs2fbjYRJvyr9AqpMnFY4GdywG9qzVeKs) 10건, [`FLontMgZt…e67Cu`](https://solscan.io/account/FLontMgZteeSjY5R21c43MGVgbw2yBxqh3YVpoLe67Cu) 9건, [`EvUai3un3…QEVZ8`](https://solscan.io/account/EvUai3un39rdSa4EKReEkuBqRDA32K3rCTxBmxBQEVZ8) 9건, [`FHDSimVB8…9cZhD`](https://solscan.io/account/FHDSimVB8HjBZabAZSt83kRreog7eYFWwampGws9cZhD) 7건, [`EPJr7TXW8…wnku3`](https://solscan.io/account/EPJr7TXW8bN3MmopPQKVdvBAJ5ShxMs74DqkSWNwnku3) 3건, [`FAUFt2St1…GHLHi`](https://solscan.io/account/FAUFt2St1PqirLSUVcsZNhZckQwuTGHvSsEPz9AGHLHi) 1건, [`8WEkuxtDv…CFxSV`](https://solscan.io/account/8WEkuxtDvSnuSAjLLM3BvZVwm5CTGeGPCpZeKv4CFxSV) 1건이다. 단건 공동 서명은 보류했다. 중계 주소는 개인 식별과 무관한 거래 경로 관찰 단위로만 사용했다.

## 개선 권고

1. **T4 55~59점 보조 대기열을 둔다.** 2차 DB의 미상장 67개 중 22개가 우선 대상이었다. 주소가 있는 55~59점은 AVL·BB·C98·CELR·TURBO·XAI 6개다. 검증 전 최대 28개로 27.3% 증가한다. 58점만 적용해도 이 표본에서는 같은 6개다. 우선 6개 이내 별도 예산으로 30일간 추가 탐지와 오탐을 비교한다.

2. **Solana는 민트와 공동 서명을 함께 색인한다.** Alpha의 CT_501을 Solana로 연결하고, 60점 이상은 기존 5곳과 지급원 11곳의 계정·서명 교집합을 본다. 동일 시드와 2회 이상 공동 서명하면 후보, 실제 ATA 렌트 지급과 전액 집금이 추가되면 상향한다. 단건 외부 지급 ATA는 보류한다. 0.009895 SOL을 수초 내 두 곳에 보낸 뒤 상호 소액 이체한 흔적은 자산 미지정 관찰에만 쓴다.

3. **기관 발행은 별도로 검증한다.** 발행자 공식 메타데이터·민트 권한을 먼저 고정한다. 72시간 내 동일 계정의 0.01~100개 mintToChecked 뒤 1만 배수 발행을 관찰하고 0.0015~0.002 SOL 보충도 기록한다. 알려진 운영 서명 또는 집금처 일치가 없으면 상장 경보를 내지 않는다. 이번 60,000이 대표적 반례다.

4. **가스 감시는 체인 간 주소 재사용과 지연을 반영한다.** 10~60초를 우선 검사하고, 같은 지급원·전액·기존 집금처가 맞을 때 61~90초도 검증하면 이 표본 1/6에서 6/6으로 늘어난다. 0.001 ETH 외부 지급은 별도 처리한다. CDN은 5~10분 저빈도 보조 확인에 그치고 첫 HTTP 200과 이전 404를 함께 저장한다.

## 감사 기록과 미조사 범위

수집 2026-12-31 13:55:43 (T+00:27:55) ~ 2026-12-31 14:37:02 (T+01:09:14). 집계는 조사 스크립트가 남긴 HTTP 시도 기준이다. 브라우저·문서 검색과 도구 설치는 제외했다. 주문, 서명 요청, 운영 커서 갱신, 외부 게시를 수행하지 않았다.

거래 CSV의 finality 열은 Solana finalized와 Ethereum #26748122 이하를 확정으로 표시한다. 블록 본문은 그 이후 88블록까지 대조했다. 주소 CSV의 근거 시각은 대표 거래 한 건을 가리키며 소유권 등록 시각은 아니다. 원화 가치나 사전 상장 확률은 추정하지 않았다.

초기 서명 이력과 현재 계정 상태의 판정 시각은 서로 다르다. 11월·10월 SOL 송금은 새로 발견한 소유 주소의 출처만 확인한 창 밖 표본이다. 보유 계정이 없으면 0 보유로 해석할 수 있지만 과거 거래 부재의 단독 증거로 쓰지 않았다.

**Solana** · T-72h 슬롯 486,862,980, T0 488,060,245. 기존 시드 보강 488,075,645(2026-12-31 14:23:12 (T+00:55:24)), POPCAT 전용 스냅샷 488,076,371(2026-12-31 14:25:49 (T+00:58:01)). 기존 5곳의 성공 서명 194개 중 193개의 명령과 잔액을 확인했다. 2026-12-30 19:10:15 (T-18:17:33) 1건은 429로 본문 미확인이다. 초기 10개 목적 ATA는 소유자별 계정 조회, 표준 주소, 서명 이력 모두 비어 있었다.

USDGO 민트 참조 서명은 창 시작 이전까지 조회했다. 창 내 공지 전 34,194건과 지급원 11곳을 대조해 성공 교집합 0건이었다. 민트를 명시하지 않는 전송은 여기서 빠질 수 있다. POPCAT 민트 참조 보조 표본은 2026-12-31 13:42:57 (T+00:15:09)부터 2026-12-31 14:23:53 (T+00:56:05)까지다. 429로 이전 페이지는 미확인이다. 기존 시드·연관 ATA별 72시간 조회와 구분한다. 구간 거래 전수는 대상 시드·계정 범위에 한정된다. 신규 중계 1개 ATA의 이력과 1개 입금 원문, 민트 전체 순위 및 비표준 계정은 미확인이다.

**Ethereum** · 시작 #26726435(2026-12-28 13:27:59 (T-71:59:49)), 공지 직후 첫 블록 #26747879(2026-12-31 13:27:59 (T+00:00:11)), 확정 #26748122(2026-12-31 14:17:11 (T+00:49:23)), 상단 #26748210(2026-12-31 14:34:47 (T+01:06:59)). 초기 Alchemy 계약별 Transfer와 48개 송금원 외부 이체, 이후 SQD 필터를 결합했다. 같은 해시가 두 높이에 나타난 TURBO 1건과 외부 이체 10건은 영수증으로 올바른 블록을 골랐다. 계약별 전체 Transfer와 특정 주소의 외부 ETH 이동은 별도 모집단이다.

| SQD 독립 대조 | 블록 | SQD 로그 | Alchemy | 한쪽만 존재 |
| --- | --- | --- | --- | --- |
| eth | 26726435~26730209 | 212 | 212 | 0 |
| tailmid | 26748016~26748112 | 199 | 199 | 0 |
| tailend | 26748113~26748160 | 34 | 34 | 0 |
| tailaux | 26748161~26748210 | 27 | 27 | 0 |

거래 CSV 2,343행은 성공 확인된 이동 단위다. 거래당 여러 행이 가능하다. TURBO 1,891행 중 91행은 영수증까지 직접 대조했다. 검증 열에 근거가 나온다. Solana는 스왑·타 종목 연결 근거를 포함했다. 실패한 명령과 창 밖 비교 거래는 제외했다. 금액을 분석할 때 raw 열은 문자열로 읽어야 한다. 이동 횟수와 서명 수를 구분했다. Ethereum의 미확정 구간은 별도 표기했다.

| 호스트 | HTTP 시도 | 200 | 403 | 429 | 529 | 기타 |
| --- | --- | --- | --- | --- | --- | --- |
| alchemy | 530 | 530 | 0 | 0 | 0 | 0 |
| api-manager.upbit.com | 7 | 7 | 0 | 0 | 0 | 0 |
| api.dexscreener.com | 3 | 3 | 0 | 0 | 0 | 0 |
| api.mainnet-beta.solana.com | 973 | 967 | 0 | 6 | 0 | 0 |
| api.upbit.com | 7 | 7 | 0 | 0 | 0 | 0 |
| ccx.upbit.com | 14 | 14 | 0 | 0 | 0 | 0 |
| eth.blockscout.com | 1 | 0 | 1 | 0 | 0 | 0 |
| ethereum-rpc.publicnode.com | 174 | 171 | 3 | 0 | 0 | 0 |
| portal.sqd.dev | 59 | 21 | 0 | 0 | 38 | 0 |
| static.anchorage-production.com | 1 | 1 | 0 | 0 | 0 | 0 |
| static.upbit.com | 6 | 4 | 2 | 0 | 0 | 0 |

HTTP 총 1,775회, 200 외 50회(403 6, 429 6, 529 38), timeout 0회. 403은 한국어 백서 2개·ETH 공개 로그·상태 배치·과거 잔액 보조 대조·주소 라벨 조회다. 429는 Solana 상위 계정·일부 거래 본문·이력 페이지다. 해당 요청은 중지했다. SQD 529로 Ethereum 초기 일부 구간과 Solana 광범위 스트림 대조를 완료하지 못했다.

**Alchemy 530회 · 추정 29,442 / 30,000 CU**. [공식 요율](https://www.alchemy.com/docs/reference/compute-unit-costs)에 따라 alchemy_getAssetTransfers 188회 × 120, eth_getTransactionCount 169회 × 20, eth_getCode 111회 × 20, eth_getBlockByNumber 7회 × 20, eth_getTransactionReceipt 34회 × 20, eth_call 7회 × 26, eth_getTransactionByHash 14회 × 20로 계산했다. 실제 청구서 대조는 미확인이다.

조사 시작·종료 시 monitor 코드와 웹 파일, DB 본체·WAL 및 체인별 head·cursor 해시가 일치했다. 원본 4개는 이전 입력 검사 기록과도 일치했다. 생성 스크립트·조사 응답 캐시·산출물에서 설정된 시크릿 값과 키가 포함된 URL 미검출을 확인했다.

| 보호 원본 | SHA-256 | 검증 |
| --- | --- | --- |
| AGENTS.md | e8b7550024de4e46ea13cde6c11b5637fc4027db1e5b75a52b9cdd5ffeaeb112 | 일치 |
| Upbit-Event-Wallets-20261230.csv | ebe98ff1b31e9b4ad5d1573f6878ed6e7fdd2f491236b56635ff06e3dfc256e5 | 일치 |
| Upbit-Gas-Wallets-20261230.csv | 06c73b4a84c3238f90632241f139a8f06c038b9bcb0bf393bd490c6bceaf4b85 | 일치 |
| data/eth_pool.json | ef80f4e2b5bb827a2c8cb43b1a4d4df9b66c2f3f7ff37310f394c1a941bb1547 | 일치 |

주소 일치와 공동 서명은 운영 연관성을 판단하는 단서다. 공식 지갑 소유나 상장 내부 결정 시점을 입증하지 않는다. 거래소 발표 뒤 확인한 주소를 사전 모델 성과에 소급하지 않았다.
