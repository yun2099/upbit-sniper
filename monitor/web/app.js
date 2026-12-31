"use strict";
(() => {
  const $ = id => document.getElementById(id);
  const snapshot = JSON.parse($("data").textContent);
  $("data").remove();
  const live = !snapshot;
  const tabs = {
    alerts: ["경보", "등급 순위와 무관하게 최신 기록부터 표시합니다.", "심볼, 지갑, 거래 해시 검색"],
    watch: ["보류", "추가 확인이 필요한 WATCH 경보입니다. 지갑 소유와 거래지원 여부는 미확인입니다.", "보류 근거, 계약, 지갑 검색"],
    ...(live||snapshot?.reverse_scan ? {reverse_scan:["T3 검사","최근 수동 검사입니다. 테스트 수량만으로 실제 시험 입금을 확정할 수 없습니다.","심볼, 계약, 이름, 판정 근거 검색"]} : {}),
    ...(live||snapshot?.intel_watchlist_rank ? {
      intel_watchlist_rank:["T4 · 사전 인텔리전스","거래소 교집합 순위와 T3 우선 검사 대상입니다. 점수는 상장 확률을 뜻하지 않습니다.","심볼, 거래소, 계약, 선정 근거 검색"],
      intel_signals:["T4 관측 기록","조사별 기록입니다. 동일 제안이나 대기 거래가 반복될 수 있습니다.","프로젝트, 심볼, 유형, 출처 검색"],
      snapshot_proposals:["Snapshot 제안","최근 조사에서 키워드가 확인된 제안입니다. 상세에서 문맥과 원문을 확인하세요.","제안 제목, 공간, 키워드 검색"],
      safe_pending:["Safe 대기 큐","현재 nonce 이상의 미실행 호출입니다. 승인은 실제 출금에 포함되지 않습니다.","Safe, 수신자, 계약, 심볼 검색"],
      exchange_diff:["거래소 변경","직전 유효 관측과 비교한 변화입니다. 첫 기준선과 접근 제한은 제외합니다.","거래소, 네트워크, 심볼, 이전 상태 검색"],
      intel_coverage:["T4 조회 범위","최신 조사에서 항목별로 확인된 응답입니다. 0은 HTTP 응답이 없는 경우입니다.","출처, 프로젝트, 도메인, 확인 상태 검색"]
    } : {}),
    ...(snapshot?.inventory ? {inventory:["보유 계약","체인별 양수 잔액 계약입니다. 상세에서 지갑과 검증 근거를 확인하세요.","계약, 지갑, 심볼, 분류 검색"]} : {}),
    chains: ["체인 상태", "실패율은 누적 실패 요청 수를 전체 요청 수로 나눈 값입니다.", "체인명, 네트워크 코드, 상태 검색"],
    wallets: ["감시 지갑", "같은 주소도 체인과 역할에 따라 여러 행으로 표시됩니다.", "주소, 등록 근거 검색"],
    paths: ["이동 경로", "한 행은 하나의 이동입니다. 상세에서 전체 주소를 확인하세요.", "송·수신 주소, 거래 해시 검색"],
    bridges: ["브리지", "목적지의 네트워크 지원 여부를 구분합니다.", "브리지명, 목적지, 수신 주소 검색"],
    ignored: ["제외 로그", "경보 집계에서 제외한 기록과 근거입니다.", "제외 근거, 심볼, 거래 해시 검색"]
  };
  const labels = {
    reference:"원문",section:"영역",score:"종합 점수",base_score:"교집합 점수",venues:"거래소",priority:"T3 우선 검사",
    item:"조회 항목",code:"HTTP",previous:"직전 자료 (KST)",
    run:"조사 번호",rank:"선정 순위",logs:"양수 전송",tests:"테스트 수량 구간",pairs:"정수 조합",hits:"신규 등록",note:"조합 판정 내역",
    category:"분류",outside:"733개 기준",gecko:"CoinGecko",holders:"보유 지갑 수",addresses:"보유 지갑",supply:"총공급량",decimals:"소수 자릿수",price:"DEX 단가 ($)",first_in:"최초 수신 (KST)",sender:"송신자",sender_type:"송신자 분류",verified:"대조 일치",dex_time:"DEX 조회 (KST)",
    destination_tag:"Destination Tag",issuer:"발행자",paired_total:"동일 태그 합계",chain:"체인", grade:"등급", role:"역할", status:"상태", track:"트랙", hop:"홉", kind:"유형", active:"감시 상태",
    name:"이름", destination:"목적지", supported:"목적지 지원", symbol:"심볼", token:"컨트랙트", amount:"수량", kst:"시각 (KST)",
    krw:"원화 가치 (원)", liquidity:"DEX 유동성 ($)", volume:"24시간 거래량 ($)", alpha:"Binance Alpha", wallet:"지갑",
    tx:"거래 해시", path:"전체 경로", reason:"판단 근거", detail:"검증 내역", sent:"전달 채널", id:"기록 ID",
    net:"네트워크 코드", head:"최신 블록", cursor:"처리 블록", requests:"요청 수", failures:"실패 수", error:"최근 오류",
    details:"조사 범위", failure_pct:"요청 실패율", address:"주소", source:"등록 근거", src:"송신자", dst:"수신자",
    asset:"자산", block:"블록 번호", elapsed:"경과 시간(초)", canonical:"공식 브리지", recipient:"목적지 주소", evidence:"판별 근거"
  };
  const values = {
    priority:{0:"일반 · 보류",1:"우선 검사"},status:{ok:"정상", partial:"부분 조회", error:"오류", height:"높이만 조회", unsupported:"미지원", pending:"대기",done:"완료",queued:"미완료"},
    role:{collector:"집금처",bithumb_event:"빗썸 이벤트",bithumb_funder:"빗썸 공급원",bithumb_watch:"빗썸 교체 후보",hot:"핫월렛",main:"분배 지갑",gas:"가스 송금원",cold:"콜드월렛",event:"이벤트",deposit:"입금 풀",recovery:"반환 회수",
      observe:"관찰 대상",pool_watch:"분배 후보",relay:"릴레이", gas_receiver:"가스 수신",gas_target:"가스 수신",candidate:"후보",pruned:"추적 중단",
      sol_funded:"소액 SOL 수신",reverse_watch:"T3 · 미귀속 감시"},
    grade:{WATCH:"WATCH · 보류"},active:{1:"감시 중",0:"비활성"},supported:{1:"지원",0:"미지원"},canonical:{1:"공식",0:"제3자"},
    track:{BT:"BT · 빗썸",T4:"T4 · 사전 인텔리전스",T1:"T1 · 이벤트",T2:"T2 · 릴레이",T3:"T3 · 역방향 정수 입금"},sent:{local:"로컬",telegram:"텔레그램",discord:"디스코드"},
    chain:{evm:"EVM 공통",eth:"Ethereum",base:"Base",bsc:"BNB Smart Chain",pol:"Polygon",arb:"Arbitrum",op:"Optimism",
      avax:"Avalanche",linea:"Linea",world:"World Chain",kaia:"Kaia",solana:"Solana",tron:"TRON",xrp:"XRP Ledger"}
  };
  const tones = {ok:"good",done:"good",queued:"warn",partial:"warn",error:"danger",height:"info",CRITICAL:"CRITICAL",HIGH:"HIGH",WATCH:"WATCH"};
  const view = {tab:"alerts", page:1, limit:25, q:"", filters:{}};
  const defined = v => v !== null && v !== undefined && v !== "";
  const str = v => defined(v) ? String(v) : "미확인";
  const compact = v => str(v).length > 20 ? str(v).slice(0,8) + "…" + str(v).slice(-6) : str(v);
  const trim = (v,n=88) => str(v).length > n ? str(v).slice(0,n) + "…" : str(v);
  // Format decimal strings without ever converting token quantities to an IEEE-754 number.
  const number = v => str(v).replace(/^(-?\d+)(\.\d+)?$/, (_,a,b) => a.replace(/\B(?=(\d{3})+(?!\d))/g, ",") + (b || ""));
  const unit = (v,suffix) => !defined(v) || v==="미확인" ? "미확인" : number(v)+suffix;
  const val = (k,v) => {
    if (!defined(v)) return "미확인";
    if (k==="hop") return v+"홉";
    if (k==="failure_pct") return unit(v,"%");
    if (["amount","krw","liquidity","volume","requests","failures"].includes(k)) return number(v);
    if (values[k] && Object.hasOwn(values[k],v)) return values[k][v];
    return k==="chain" ? str(v).toUpperCase() : str(v);
  };
  function el(tag,text,css) {
    const e = document.createElement(tag);
    if (text !== undefined) e.textContent = String(text);
    if (css) e.className = css;
    return e;
  }
  function button(text,action,css) {
    const b=el("button",text,css);
    b.type="button";
    b.onclick=action;
    return b;
  }
  function status(text,tone) {
    $("mode").className="pill "+tone;
    $("mode").textContent=text;
  }
  const pair = (v,note,mono=false) => {
    const box=el("div");
    box.append(typeof v==="string" ? el("b",v,mono?"mono":"") : v);
    if (defined(note)) box.append(el("small",note));
    return box;
  };
  const pill = (v,css) => el("span",v,"pill "+(css||""));
  const badge = (key,v) => pill(val(key,v), Object.hasOwn(tones,v) ? tones[v] : "");
  function route(value,full=false,bridge=false) {
    if (!value) return el("span","미확인");
    const groups=value.split(" · ");
    const box=el("div");
    groups.forEach((group,g)=>{
      const nodes=group.split(/\s*→\s*/).filter(Boolean);
      const segment=el(full?"ol":"div",undefined,full?"":"path");
      if (groups.length>1) box.append(el("small",g===0?"자금 경로":"토큰 이동"));
      nodes.forEach((addr,i)=>{
        if (full) {
          const li=el("li");
          let step=i===0?"시작":i+"홉";
          if (bridge && i===nodes.length-2) step="브리지";
          if (bridge && i===nodes.length-1) step="목적지";
          li.append(el("b",step),el("code",addr));
          segment.append(li);
        } else {
          if (i) segment.append(el("em","→"));
          const addrSpan=el("span",compact(addr),"mono");
          addrSpan.title=addr;
          segment.append(addrSpan);
        }
      });
      box.append(segment);
    });
    return box;
  }
  let lastChecks="";
  function checks() {
    const jobs=summary.jobs || [];
    $("checks").hidden=!jobs.length;
    const key=JSON.stringify(jobs);
    if (!jobs.length){lastChecks="";return;}
    if (key===lastChecks) return;
    lastChecks=key;
    const alpha=jobs.find(j=>j.task==="alpha");
    const indexes=jobs.filter(j=>j.task==="index");
    const reference=jobs.find(j=>j.task==="reference");
    const title=[summary.case?"실측 범위와 미확인 건수":"검사 진행률"];
    if (reference) title.push("기준 목록 "+number(reference.cursor)+" / "+number(reference.total));
    if (alpha) title.push(alpha.chain.toUpperCase()+" Alpha "+number(alpha.cursor)+" / "+number(alpha.total)+"쌍");
    if (indexes.length) title.push("보유 목록 "+indexes.length+"개 체인");
    $("checksTitle").textContent=title.join("　·　");
    $("checksBody").replaceChildren(...jobs.map(j=>{
      const box=el("div"), p=el("progress");
      const task=j.task==="alpha"?"Alpha 대조":j.task==="index"?"보유 목록":j.task==="reference"?"기준 목록":j.task;
      const title=val("chain",j.chain)+" · "+task;
      p.max=Math.max(1,j.total||0);
      p.value=j.cursor||0;
      p.setAttribute("aria-label",title);
      box.append(el("b",title),p,el("span",number(j.cursor)+" / "+number(j.total)+" · 오류 "+number(j.errors)),
                 el("small",str(j.info)),el("small",str(j.kst)+" KST"));
      return box;
    }));
  }

  if ((location.hash.toLowerCase()==="#t4" || document.body.dataset.panel==="t4") && tabs.intel_watchlist_rank) {
    view.tab="intel_watchlist_rank";
    $("q").placeholder=tabs[view.tab][2];
    $("q").setAttribute("aria-label",tabs[view.tab][2]);
  }
  let summary, activeRequest, lastRows="", lastFilters="", lastMetrics="", paused=false, timer;
  const options = (tab) => tab==="watch" ?
    Object.fromEntries(Object.entries(summary.filters.alerts).filter(([k])=>k!=="grade")) : summary.filters[tab];
  function change(tab,filters={},q="") {
    view.tab=tab;
    view.filters=filters;
    view.q=q;
    view.page=1;
    $("q").value=q;
    $("q").placeholder=tabs[tab][2];
    $("q").setAttribute("aria-label",tabs[tab][2]);
    clearTimeout(timer);
    if (summary) controls();
    refresh();
  }
  const isIntel = key => key.startsWith("intel_") || ["snapshot_proposals","safe_pending","exchange_diff"].includes(key);
  const intelHome = "intel_watchlist_rank";
  const ranks = button("교집합 순위",()=>change(intelHome));
  $("intelTabs").append(ranks);
  for (const [key,[name]] of Object.entries(tabs)) {
    const btn=button(name,()=>change(key));
    btn.id="tab-"+key;
    btn.append(el("small","–"));
    $(isIntel(key) && key!==intelHome ? "intelTabs" : "tabs").append(btn);
  }
  function controls() {
    const {tab,filters}=view;
    $("intelTabs").hidden=!isIntel(tab);
    ranks.setAttribute("aria-pressed",String(tab===intelHome));
    for (const key of Object.keys(tabs)) {
      const button=$("tab-"+key);
      if(isIntel(key)) button.hidden=!(key in summary.counts);
      if(key==="reverse_scan") button.hidden=!summary.counts[key];
      button.setAttribute("aria-pressed",key===tab || (key===intelHome&&isIntel(tab))?"true":"false");
      button.lastChild.textContent=number(key==="watch"?(summary.grades.WATCH||0):summary.counts[key]);
    }
    $("heading").textContent=tabs[tab][0];
    $("hint").textContent=tabs[tab][1];
    const fingerprint = JSON.stringify([tab,options(tab),filters]);
    if (lastFilters===fingerprint) return;
    lastFilters=fingerprint;
    $("filters").replaceChildren();
    for (const [key,list] of Object.entries(options(tab)||{})) {
      if (isIntel(tab)&&!list.length) continue;
      const select=el("select"), title=isIntel(tab)&&key==="source"?"출처":labels[key];
      select.setAttribute("aria-label",title);
      select.add(new Option(title+" 전체",""));
      for (const v of list) select.add(new Option(val(key,v),v));
      if (filters[key] && !list.includes(filters[key])) select.add(new Option(val(key,filters[key]),filters[key]));
      select.value=filters[key] || "";
      select.classList.toggle("filtered",Boolean(select.value));
      select.onchange=()=>{
        if (select.value) view.filters[key]=select.value;
        else delete view.filters[key];
        select.classList.toggle("filtered",Boolean(select.value));
        lastFilters=JSON.stringify([tab,options(tab),view.filters]);
        view.page=1;
        refresh();
      };
      $("filters").append(select);
    }
  }
  function overview() {
    const {counts:c,grades:g,statuses:s,requests,failures,active_wallets,hot_wallets}=summary;
    $("time").textContent=(live?"조회 ":"내보냄 ")+summary.kst+" KST";
    $("scan").textContent="최근 체인 기록 "+(summary.last_scan_kst||"없음");
    $("subtitle").textContent=live?"저장된 감시 결과입니다. 스캔은 별도 프로세스에서 실행됩니다.":"내보낸 시점의 누적 기록입니다. 모든 검색과 필터는 이 파일에서 동작합니다.";
    if(summary.case) {
      const audit=summary.case;
      document.title="업비트 지갑 추적 · "+audit.date;
      document.querySelector("h1").textContent=audit.title||"업비트 지갑 추적 · 1회 조사";
      $("subtitle").textContent=audit.label;
      $("scan").textContent=audit.cutoff;
      $("findings").hidden=false;
      $("findings").replaceChildren(...audit.notes.map(([title,body])=>{
        const box=el("article");
        box.append(el("strong",title),el("p",body));
        return box;
      }));
    }
    if(!summary.case && summary.early?.length) {
      $("findings").hidden=false;
      $("findings").replaceChildren(...summary.early.map(([title,body])=>{
        const box=el("article");
        box.append(el("strong",title),el("p",body));
        return box;
      }));
    }
    checks();
    const blocks=[
      ["전체 경보",number(c.alerts),"CRITICAL "+number(g.CRITICAL||0)+" · HIGH "+number(g.HIGH||0)+" · WATCH "+number(g.WATCH||0),"alerts"],
      [summary.case?"블록 추적 완료":"정상 체인",number(s.ok||0)+" / "+number(c.chains),"부분 "+number(s.partial||0)+" · 높이만 "+number(s.height||0)+" · 오류 "+number(s.error||0)+" · 미지원 "+number(s.unsupported||0),"chains"],
      ["감시 주소",number(active_wallets),"중복 제외 · 핫월렛 "+number(hot_wallets)+"개","wallets"],
      [summary.case?"조사 중 요청 실패":"누적 요청 실패",number(failures)+"건",requests ? number(requests)+"회 요청 · 실패율 "+(failures/requests*100).toFixed(2)+"%":"요청 이력 없음","chains"]
    ];
    const fingerprint=JSON.stringify(blocks);
    if(fingerprint===lastMetrics) return;
    lastMetrics=fingerprint;
    $("metrics").replaceChildren(...blocks.map(([title,value,note,tab])=>{
      const b=button("",()=>change(tab),"metric");
      b.append(el("b",title),el("strong",value),el("small",note));
      return b;
    }));
  }
  function describe(r) {
    const tab=view.tab;
    $("detailName").textContent=tabs[tab][0]+" 상세";
    const dl=el("dl");
    function add(key,v) {
      const row=el("div"), dd=el("dd");
      if (key==="path") dd.append(route(v,true,tab==="bridges" || r.kind==="브리지 호출"));
      else if (key==="detail") dd.textContent=JSON.stringify(v,null,2);
      else if (["address","src","dst","wallet","token","recipient","tx","id"].includes(key)) dd.append(el("code",str(v)));
      else dd.textContent=val(key,v);
      if (["address","wallet","token","recipient"].includes(key) && v && v!=="미확인" && v.length<=256) {
        dd.append(button("이 주소의 이동 경로",()=>{
          $("detail").close();
          change("paths",{},v);
        },"related"));
      }
      if (key==="reference" && /^https:\/\/(snapshot\.(org|box)|github\.com|xangle\.io)\//.test(v)) {
        const a=el("a","공개 원문 열기 ↗");
        a.href=v;
        a.target="_blank";
        a.rel="noopener noreferrer";
        dd.replaceChildren(a);
      }
      if (key==="tx" && r.link && /^https:\/\//.test(r.link)) {
        const a=el("a","탐색기에서 거래 열기 ↗");
        a.href=r.link;
        a.target="_blank";
        a.rel="noopener noreferrer";
        dd.append(a);
      }
      row.append(el("dt",isIntel(tab)&&key==="source"?"출처":labels[key]||key),dd);
      dl.append(row);
    }
    const keys=new Set(["kst","chain","grade","track","kind","reason","path","tx",...Object.keys(r)]);
    for (const k of keys) {
      if (!Object.hasOwn(r,k) || ["ts","link","id"].includes(k)) continue;
      if (k==="detail" && (!r[k] || !Object.keys(r[k]).length)) continue;
      add(k,r[k]);
    }
    if (r.id) add("id",r.id);
    if (tab==="chains") {
      for(const job of (summary.jobs||[]).filter(j=>j.chain===r.chain)) {
        add("작업 · "+job.task,[job.kst,number(job.cursor)+" / "+number(job.total),"오류 "+number(job.errors),job.info].filter(defined).join("\n"));
      }
    }
    $("detailBody").replaceChildren(dl);
    $("detail").showModal();
    $("detail").scrollTop=0;
  }
  const tableSpec = {
    intel_watchlist_rank:["순위 · 점수","종목 · 마켓","지원 거래소","계약 · 체인","T3 우선 검사"],
    intel_signals:["등급 · 시각 (KST)","심볼 · 출처","관측 유형","상태","판단 근거"],
    snapshot_proposals:["등급 · 작성 (KST)","공간 기호","투표 상태","키워드","제안 · 공간"],
    safe_pending:["등급 · 제출 (KST)","자산 · 수량","Safe · 체인","호출 · 수신자","판단 근거"],
    exchange_diff:["등급 · 시각 (KST)","심볼","출처","변경 유형","이전 → 현재"],
    intel_coverage:["관측 (KST)","출처","조회 항목","HTTP","판정 · 직전 자료"],
    reverse_scan:["순위 · 체인","토큰 · 계약","검사 상태 · 전송","수량 조건 · 정수 조합","감시 등록 · 시장 대조"],
    inventory:["체인 · 기준","토큰 · 컨트랙트","분류 · 보유 주소","시장 대조","판단 근거"],
    alerts: ["등급 · 시각 (KST)","체인 · 트랙","자산 · 수량","원화 가치","판단 근거"],
    watch: ["등급 · 시각 (KST)","체인 · 트랙","자산 · 수량","원화 가치","보류 근거"],
    ignored: ["등급 · 시각 (KST)","체인 · 트랙","자산 · 수량","주소","제외 사유"],
    chains: ["체인","상태 · 시각 (KST)","처리 · 최신 블록","누적 요청 · 실패","범위 및 오류"],
    wallets: ["체인","역할 · 상태","주소","등록 시각 (KST)","등록 근거"],
    paths: ["체인 · 시각 (KST)","트랙 · 구간","자산 · 수량","유형 · 경과 시간","이동 경로"],
    bridges: ["등급 · 시각 (KST)","브리지","출발 → 목적지","자산 · 수량","목적지 주소"]
  };
  function cells(r) {
    const chain=val("chain",r.chain), track=val("track",r.track), hop=val("hop",r.hop);
    const stamp=pair(badge("grade",r.grade),r.kst||"미확인");
    const amount=pair(str(r.symbol||r.asset),number(r.amount));
    switch(view.tab) {
      case "intel_watchlist_rank": return [
        pair("#"+r.rank,r.score+"점 · 교집합 "+r.base_score),pair(str(r.symbol),r.status+" · "+str(r.name)),
        pair(r.venues),pair(compact(r.token),chain,true),pair(pill(val("priority",r.priority),r.priority?"good":""),r.reason)];
      case "intel_signals": return [stamp,pair(str(r.symbol),r.source),pair(r.kind,"T4 · #"+r.run),pair(str(r.status)),pair(trim(r.reason,150))];
      case "snapshot_proposals": return [stamp,pair(r.symbol,r.detail?.["프로젝트"]),pair(r.status),
        pair((r.detail?.["키워드"]||[]).join(", ")),pair(trim(r.reason,140))];
      case "safe_pending": return [stamp,amount,pair(compact(r.wallet),chain,true),
        pair(r.kind,compact(r.recipient)),pair(r.reason,r.status+" · nonce "+str(r.detail?.nonce))];
      case "exchange_diff": return [stamp,pair(str(r.symbol),r.status),pair(r.source),pair(r.kind),pair(trim(r.reason,140))];
      case "intel_coverage": return [pair(r.kst),pair(r.source),pair(r.item||"전체 목록"),
        pair(pill(r.code||"–",r.code===200?"good":r.code===404?"":"warn")),pair(r.status,r.previous||"첫 관측")];
      case "reverse_scan": return [
        pair("#"+r.rank,chain),pair(str(r.symbol),compact(r.token),true),
        pair(badge("status",r.status),unit(r.logs,"건")),
        pair("소액 "+unit(r.tests,"건"),"정수 조합 "+unit(r.pairs,"건")),
        pair("신규 "+unit(r.hits,"건"),"유동성 $"+number(r.liquidity)+" · Alpha "+str(r.alpha))];
      case "inventory": return [
        pair(chain,r.outside),pair(trim(r.symbol,24),compact(r.token),true),
        pair(r.category,unit(r.holders,"곳")),pair("Alpha "+str(r.alpha),"CoinGecko "+str(r.gecko)),
        pair(trim(r.reason),trim(r.name,50))];
      case "chains": return [
        pair(r.name||chain,[chain,r.net].filter(Boolean).join(" · ")),pair(badge("status",r.status),r.kst||"미확인"),
        pair(number(r.cursor),"최신 "+number(r.head)),pair(unit(r.requests,"회"),"실패 "+number(r.failures)+" · "+unit(r.failure_pct,"%")),
        pair(trim(r.details||r.error),r.details&&r.error?trim(r.error,65):"")];
      case "wallets": return [
        pair(chain,hop),pair(val("role",r.role),val("active",r.active)),
        pair(compact(r.address),null,true),pair(str(r.kst)),pair(trim(r.source))];
      case "paths": return [
        pair(chain,r.kst||"미확인"),pair(track,hop),amount,pair(str(r.kind),unit(r.elapsed,"초")),route(r.path||[r.src,r.dst].filter(Boolean).join(" → "))];
      case "bridges": return [
        stamp,pair(str(r.name),val("canonical",r.canonical)),pair(chain+" → "+str(r.destination),val("supported",r.supported)),
        amount,pair(compact(r.recipient),hop,true)];
      default: return [
        stamp,pair(chain,track+" · "+hop),amount,view.tab!=="ignored"?pair(unit(r.krw,"원"),"Alpha "+str(r.alpha)):pair(compact(r.wallet),null,true),
        pair(trim(r.reason),trim(r.kind,60))];
    }
  }
  function render(page) {
    view.page=page.page;
    const {tab}=view, headings=tableSpec[tab];
    $("rows").setAttribute("aria-busy","false");
    $("results").textContent=number(page.total)+"건";
    $("page").textContent=number(page.page)+" / "+number(page.pages);
    $("prev").disabled=page.page<=1;
    $("next").disabled=page.page>=page.pages;
    const key=JSON.stringify([tab,page.items,tab==="chains"?summary.jobs:null]);
    if (key===lastRows) return;
    lastRows=key;
    if (!page.items.length) {
      const empty=el("div",undefined,"empty");
      const filtered=view.q||Object.keys(view.filters).length;
      empty.append(el("b",filtered?"검색 결과가 없습니다.":"아직 "+tabs[tab][0]+" 기록이 없습니다."));
      if (filtered) empty.append(el("p","검색어를 줄이거나 조건을 초기화하세요."),button("조건 초기화",()=>change(tab)));
      else if(tab.startsWith("intel_")||["snapshot_proposals","safe_pending","exchange_diff"].includes(tab))
        empty.append(el("p","첫 관측이거나 공개 응답이 제한되었을 수 있습니다."),button("T4 조회 범위 보기",()=>change("intel_coverage")));
      else if(tab!=="chains") empty.append(el("p","체인별 처리 블록과 조회 범위를 함께 확인하세요."),button("체인 상태 보기",()=>change("chains")));
      else empty.append(el("p","첫 스캔이 기록되면 체인별 상태가 표시됩니다."));
      $("rows").replaceChildren(empty);
      return;
    }
    const table=el("table"), head=el("thead"), body=el("tbody"), tr=el("tr");
    table.setAttribute("aria-label",tabs[tab][0]);
    for(const col of [...headings,"상세"]) tr.append(el("th",col));
    head.append(tr);
    for(const r of page.items) {
      const row=el("tr");
      cells(r).forEach((v,i)=>{
        const td=el("td");
        td.dataset.label=headings[i];
        td.append(v);
        row.append(td);
      });
      const last=el("td"), show=button("상세",()=>describe(r),"show");
      show.setAttribute("aria-label",val("chain",r.chain)+" "+str(r.symbol||r.address||r.kst||r.name)+" 상세");
      last.append(show);
      row.append(last);
      body.append(row);
    }
    table.append(head,body);
    $("rows").replaceChildren(table);
  }
  function local() {
    const {tab,q,limit,filters}=view;
    const criteria=Object.entries(filters);
    const needle=q.trim().toLowerCase();
    let rows=tab==="watch"?snapshot.alerts.filter(r=>r.grade==="WATCH"):snapshot[tab];
    if (needle||criteria.length) rows=rows.filter(r=>criteria.every(([k,v])=>String(r[k])===v) &&
      (!needle||Object.keys(r).some(k=>!["ts","error","detail","link"].includes(k) && defined(r[k]) && String(r[k]).toLowerCase().includes(needle))));
    const pages=Math.max(1,Math.ceil(rows.length/limit)), page=Math.min(pages,view.page);
    return {items:rows.slice((page-1)*limit,page*limit),total:rows.length,pages,page};
  }
  async function refresh() {
    if (activeRequest) activeRequest.abort();
    const controller=new AbortController();
    activeRequest=controller;
    const get=async url=>{
      const response=await fetch(url,{signal:controller.signal,cache:"no-store"});
      if(!response.ok) throw new Error();
      return response.json();
    };
    const params=new URLSearchParams({page:view.page,limit:view.limit,q:view.q,...view.filters});
    if (view.tab==="watch") params.set("grade","WATCH");
    $("rows").setAttribute("aria-busy","true");
    try {
      const [stats,page]=live?await Promise.all([get("/api/summary"),get("/api/"+(view.tab==="watch"?"alerts":view.tab)+"?"+params)]):[snapshot.summary,local()];
      if (controller!==activeRequest) return;
      summary=stats;
      controls();
      overview();
      render(page);
      $("error").hidden=true;
      if(!live) status("오프라인 스냅샷","info");
      else if(paused) status("자동 갱신 정지","warn");
      else status("10초마다 갱신","good");
    } catch(err) {
      if(controller!==activeRequest) return;
      status("조회 실패","danger");
      $("error").hidden=false;
      $("error").textContent=live?"조회에 실패했습니다. 로컬 서버와 데이터베이스 상태를 확인하세요.":"스냅샷 데이터를 읽지 못했습니다.";
      $("rows").setAttribute("aria-busy","false");
      $("rows").replaceChildren();
      $("results").textContent="";
      $("prev").disabled=$("next").disabled=true;
      lastRows="";
    } finally {
      if (activeRequest===controller) activeRequest=null;
    }
  }
  $("close").onclick=()=>$("detail").close();
  $("detail").onclick=e=>{if(e.target===$("detail")) $("detail").close();};
  $("clear").onclick=()=>change(view.tab);
  $("q").oninput=e=>{
    view.q=e.target.value;
    view.page=1;
    clearTimeout(timer);
    timer=setTimeout(refresh,220);
  };
  $("size").onchange=e=>{view.limit=Number(e.target.value);view.page=1;refresh();};
  $("prev").onclick=()=>{view.page=Math.max(1,view.page-1);refresh();};
  $("next").onclick=()=>{view.page++;refresh();};
  if(live) {
    $("refresh").hidden=$("pause").hidden=false;
    $("refresh").onclick=refresh;
    $("pause").onclick=()=>{
      paused=!paused;
      $("pause").textContent=paused?"갱신 재개":"갱신 정지";
      if(paused) status("자동 갱신 정지","warn");
      else refresh();
    };
    const poll=()=>{if(!document.hidden&&!paused&&!activeRequest)refresh();};
    document.addEventListener("visibilitychange",poll);
    setInterval(poll,10000);
  }
  refresh();
})();
