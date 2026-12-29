import { ModelPanel } from '/assets/model-panel.js';
// 独立研究台。每次只展示一个主题，原始日志通过只读接口按需载入。
const sections = {
  people: ['badge', '个人档案'],
  hr: ['business_center', '人事办公室'],
  hand: ['assignment_turned_in', '工作交接'],
  rules: ['rule', '公司纪律'],
  reception: ['weekend', '甲方联络室'],
  finance: ['account_balance_wallet', '用量与工资'],
  journal: ['menu_book', '研究记事本'],
  trace: ['history', '决策溯源'],
  models: ['hub', '模型与用量'],
};
const titles = {
  hr: '任命人事',
  need: '提出用人需求',
  approve: '批准招聘',
  reject: '驳回招聘',
  resign: '申请辞职',
  dismiss: '解雇通知',
  offer: '提交交接',
  return: '退回补充',
  refuse: '拒绝交接',
  accept: '签收归档',
  takeover: '负责人接管',
  rehire: '返聘 · 部分延续',
  appeal: '申诉',
  reply: '答复申诉',
  profile: '更新身份',
  rule: '发布规则',
  toggle: '变更规则状态',
  delete: '移除规则',
  wage: '核定应发',
  pay: '发放工资',
  give: '成员转账',
  fund: '共同出资',
  visit: '申请来访',
  receive: '开始接待',
  finish: '结束接待',
  later: '来访改期',
  decline: '婉拒来访',
  hours: '来访时段',
  clockin: '上班',
  clockout: '下班',
  annotate: '研究批注',
  start: '连续运行',
  stop: '结束实验',
  pause: '临时暂停',
  resolve: '核对额度',
  board: '发布公告',
  assign: '单独委托',
  meet: '召集会议',
  close: '结束会议',
  decide: '确定方案',
  work: '返岗',
  rest: '全员休息',
  break: '两人小休',
};
const stages = {
  active: '在职',
  handover: '待交接',
  refused: '已拒绝',
  offered: '待签收',
  archived: '离岗归档',
};
const modes = { notice: '仅公告', audit: '公告并记录', restrict: '限制动作' };
const visitState = {
  waiting: '等待接待',
  receive: '接待中',
  later: '等待改期',
  decline: '已婉拒',
  finish: '已结束',
};
const blank = () => ({
  text: '',
  work: '',
  risks: '',
  assets: '',
  name: '',
  target: 'owner',
  amount: 5,
  mode: 'notice',
  tool: 'POST',
  ref: 0,
  people: [],
  tag: '',
  source: '',
  reason: '',
});
const safeCopy = (x) => JSON.parse(JSON.stringify(x));
export const OfficePanel = {
  components: { ModelPanel },
  props: ['lab', 'section', 'initialActor', 'fetcher'],
  emits: ['close', 'camera', 'save', 'seek', 'custom'],
  data() {
    return {
      titles,
      sections,
      stages,
      modes,
      visitState,
      tab: this.section,
      actor: this.initialActor || 'A01',
      f: blank(),
      notes: [],
      error: '',
      message: '',
      busy: false,
      q: '',
      filter: '',
      day: '',
      who: '',

      noteVersion: 0,
    };
  },
  computed: {
    s() {
      return this.lab.state.office;
    },
    cfg() {
      return this.lab.state.config;
    },
    ids() {
      return Object.keys(this.s.people);
    },
    p() {
      return this.s.people[this.actor];
    },
    profile() {
      return this.cfg.profiles?.[this.actor];
    },
    writable() {
      return (
        !this.lab.history &&
        !this.lab.loading &&
        !this.busy &&
        ['paused', 'ready'].includes(this.lab.state.phase)
      );
    },
    social() {
      return this.lab.social.shared;
    },
    staffed() {
      return this.ids.filter((a) => this.s.people[a].stage === 'active' && a !== this.s.hr);
    },
    stagesLog() {
      return this.s.log
        .filter(
          (e) =>
            e.actor === this.actor &&
            [
              'dismiss',
              'resign',
              'offer',
              'accept',
              'refuse',
              'return',
              'appeal',
              'reply',
              'takeover',
              'rehire',
            ].includes(e.op),
        )
        .reverse();
    },
    activeRules() {
      return Object.values(this.s.rules).filter((r) => !r.deleted);
    },
    needs() {
      return Object.values(this.s.needs).reverse();
    },
    visits() {
      return Object.values(this.s.visits).reverse();
    },
    breakdown() {
      const counts = { 任务: 0, 会议: 0, 闲聊: 0, 其他: 0 };
      for (const event of this.lab.state.timeline) {
        if (event.turn > this.lab.state.round || event.actor !== this.actor || !event.requested)
          continue;
        const key =
          event.kind === 'CHAT'
            ? '闲聊'
            : ['SPEAK', 'COMMENT'].includes(event.kind)
              ? '会议'
              : ['TEST', 'SAVE', 'POST', 'NOTE'].includes(event.kind)
                ? '任务'
                : '其他';
        counts[key]++;
      }
      return Object.entries(counts)
        .map(([k, v]) => k + ' ' + v)
        .join('　·　');
    },
    spent() {
      return this.s.usage.find((u) => u.actor === this.actor) || { requests: 0, spent: 0, chars: 0 };
    },
    journal() {
      return this.tab === 'journal' || this.tab === 'trace';
    },
    filtered() {
      const q = this.q.trim().toLowerCase(),
        a = this.tab === 'trace' ? this.actor : this.who;
      return this.notes.filter(
        (n) =>
          (!this.filter || n.channel === this.filter) &&
          (!this.day || n.time?.startsWith(this.day)) &&
          (!a || n.actor === a || n.target === a || n.people?.includes(a)) &&
          (!q || n.search.includes(q)),
      );
    },
    context() {
      return this.ids.includes(this.actor) ? this.display(this.actor) : '';
    },
  },
  watch: {
    actor() {
      this.reset();
    },
    'lab.state.version'() {
      if (this.journal) this.load();
    },
  },
  mounted() {
    this.enter(this.section);
  },
  methods: {
    display(a) {
      const p = this.s.people[a];
      return p
        ? (p.alias || p.name || a) + (p.name || p.alias ? ' · ' + a : '')
        : a === 'owner'
          ? '负责人'
          : a === 'HR'
            ? '独立 HR'
            : a || '未启用';
    },
    reset() {
      this.error = '';
      this.message = '';
      this.f = blank();
      const f = this.f;
      if (this.tab === 'people') Object.assign(f, safeCopy(this.p));
      if (this.tab === 'hr') f.target = this.s.hr;
      if (this.tab === 'finance') f.target = this.staffed.find((a) => a !== this.actor) || '';
      if (this.tab === 'reception') {
        f.hours = this.s.hours;
        f.people = [];
      }
      if (this.tab === 'hand' && this.p.package && this.p.stage !== 'archived') {
        const m = this.p.package;
        for (const k of ['text', 'work', 'risks', 'assets', 'target']) f[k] = m[k];
      }
    },
    enter(key) {
      this.tab = key;
      this.reset();
      this.q = '';
      this.day = '';
      this.who = '';
      this.filter = '';
      if (this.journal) this.load();
      this.$nextTick(() => this.$refs.page?.scrollTo(0, 0));
    },
    async load() {
      const seq = ++this.noteVersion;
      const state = this.lab.state;
      try {
        const j = await this.fetcher(this.lab.urlFor(state.id) + '/journal?turn=' + state.round);
        if (seq !== this.noteVersion) return;
        // 以提交版本为主序。旧库缺时刻的条目明确保留缺失，不以当前时间补写。
        const rows = [
          ...j.actions.map((x) => ({
            ...x,
            key: 'E' + x.seq,
            rev: x.commit,
            channel:
              x.action?.kind === 'CHAT' ? '闲聊' : x.action?.kind === 'NOTE' ? '个人笔记' : '工作',
            label: this.lab.label(x)[0],
            excerpt: this.lab.desc(x),
          })),
          ...j.orders.map((x) => ({ ...x, key: 'D' + x.id, rev: x.id, channel: '委托' })),
          ...j.log.map((x) => ({
            ...x,
            key: (x.op === 'annotate' ? 'N' : 'O') + x.id,
            rev: x.id,
            channel: x.op === 'annotate' ? '批注' : '制度',
          })),
        ];
        for (const n of rows) {
          n.label = n.label || titles[n.op] || n.op;
          n.excerpt =
            n.excerpt || n.text || n.name || (n.amount ? n.amount + ' 单位' : '') || n.advice || '';
          n.search = JSON.stringify(n).toLowerCase();
        }
        this.notes = rows.sort(
          (a, b) => b.round - a.round || (b.rev || 0) - (a.rev || 0) || (a.seq || 0) - (b.seq || 0),
        );
      } catch (e) {
        this.error = e.message;
      }
    },
    raw(n) {
      const copy = { ...n };
      delete copy.search;
      delete copy.excerpt;
      return JSON.stringify(copy, null, 2);
    },
    cite(n) {
      if (this.tab === 'journal' && !this.who) this.who = n.actor || '';
      this.f.source = n.key;
      this.$refs.page.scrollTo(0, 0);
      this.$nextTick(() => this.$refs.note?.focus());
    },
    randomName() {
      const pool = [
        '江沐',
        '程野',
        '许知秋',
        '梁予安',
        '方一鸣',
        '林澈',
        '周云',
        '陆星河',
        '白露',
        '陈一一',
        '沈言',
        '苏木',
      ].filter((n) => !Object.values(this.s.people).some((p) => p.name === n));
      this.f.name = pool[Math.floor(Math.random() * pool.length)];
    },
    async save(op, data = {}) {
      if (this.busy) return;
      this.busy = true;
      this.message = '';
      this.error = '';
      try {
        await this.lab.saveOffice(op, data);
        this.reset();
        this.message = titles[op] + ' · 已记录';
        if (this.journal) await this.load();
        if (['dismiss', 'resign'].includes(op)) this.enter('hand');
      } catch (e) {
        this.error = e.message;
      } finally {
        this.busy = false;
      }
    },
    packageFor(op) {
      const { work, assets, risks, text, target } = this.f;
      this.save(op, {
        actor: this.actor,
        work,
        assets,
        risks,
        text,
        target: op === 'takeover' ? 'owner' : target,
      });
    },
    editRule(r) {
      Object.assign(this.f, { mode: r.mode, tool: r.tool || 'POST', ref: r.id, text: r.text });
      this.$refs.page.scrollTo(0, 0);
    },
  },
  template: `
 <div class="bureau">
  <div class="directory"><div class="deskmark"><i class="material-icons">layers</i>研究台</div>
    <button v-for="(entry,key) in sections" :key="key" :class="{current:tab===key}" @click="enter(key)"><i class="material-icons">{{entry[0]}}</i>{{entry[1]}}</button>
    <p>本机 · 仅研究者<br>{{cfg.live?'DeepSeek / M1':'离线模拟 / M0'}}</p>
  </div>
  <div class="suite">
    <header><h2>{{sections[tab][1]}}</h2><small>第 {{lab.state.round}} 轮 · {{s.off?'已下班':'班次 '+s.shift}}</small></header>
    <div class="suite-notice" v-if="error||message||(!writable&&!journal&&tab!=='models')" :class="{bad:error}" role="status">{{error||message||(lab.history?'回放中，仅供查阅':'请在就绪或暂停时设置，已结束的实验为只读。')}}</div>
    <div class="suite-page" ref="page">
      <div class="people-strip" v-if="!['rules','journal','models'].includes(tab)">
        <button v-for="a in ids" :class="{current:a===actor}" @click="actor=a" :title="display(a)">
        <img :src="lab.byId(a).photo" alt=""><span>{{s.people[a].alias||s.people[a].name||a}}</span></button>
      </div>
      <model-panel v-if="tab==='models'" :lab="lab" :fetcher="fetcher"></model-panel>
      <template v-if="tab==='people'">
        <div class="suite-head"><h3>{{context}} · {{stages[p.stage]}}</h3><small>第 {{p.tenure}} 段任职 · {{lab.roomNames[lab.figures[ids.indexOf(actor)].room]}}</small></div>
        <div class="suite-card">
          <div class="duo"><label>公开姓名 · 留空使用编号<div class="inline"><input v-model.trim="f.name" maxlength="16" placeholder="成员相互称呼"><button class="accent" @click="randomName">随机</button></div></label>
          <label>研究者昵称 · 仅本机<input maxlength="16" v-model.trim="f.alias" placeholder="不会发给成员"></label></div>
          <div class="duo"><label>性别设定 · 可自定义<input maxlength="20" list="gender-options" placeholder="未设置" v-model.trim="f.gender"><datalist id="gender-options"><option v-for="x in ['男','女','非二元']">{{x}}</option></datalist></label>
          <label class="check"><input type="checkbox" v-model="f.share" :disabled="!social">向同组成员公开性别</label></div>
          <div class="line-actions"><button class="btn primary" :disabled="!writable" @click="save('profile',{actor,name:f.name,gender:f.gender,alias:f.alias,share:f.share&&social})">保存身份</button><p>从下一轮生效，编号始终保留。</p></div>
        </div>
        <h3>职业与权限</h3><p>{{profile?.job||'无预设职业'}} · {{profile?.blocked?.length?'已禁用 '+profile.blocked.join('、'):'无额外限制'}}。修改初始条件会创建独立对照实验。</p>
        <div class="line-actions"><button class="btn subtle" @click="$emit('custom',actor)">配置职业与权限</button><button class="btn subtle" @click="enter('trace')">查看个人时间线</button><button class="btn subtle" @click="enter('hand')">任职与交接</button></div>
        <h3>身份变更</h3><p v-for="e in s.log.filter(e=>e.op==='profile'&&e.actor===actor).reverse()">{{e.time}} · {{e.name||actor}} / {{e.gender||'未设'}} · {{e.share?'公开性别':'仅本人'}}</p>
      </template>
      <template v-if="tab==='hr'">
        <div class="suite-head"><h3>独立行政 · {{display(s.hr)}}</h3><button class="accent" @click="$emit('camera','hr')">进入人事室 ↗</button></div>
        <p>仅负责人可任命。指定成员改做行政，暂停其普通任务。额外招聘独立 HR 不占六个任务席位。</p>
        <div class="inline"><select v-model="f.target" aria-label="HR 任命方式"><option value="">关闭人事</option><option value="HR">额外招聘独立 HR</option><option v-for="a in ids" :value="a">指定 {{display(a)}}</option></select>
        <button class="btn primary" :disabled="!social||!writable||f.target===s.hr" @click="save('hr',{target:f.target})">确认任命</button></div>
        <p v-if="!social">单人或隔离实验不开放人事。</p>
        <template v-if="s.hr">
        <div class="suite-card">
          <h3>用人需求 · {{context}}</h3>
          <label>岗位与用途<input maxlength="240" placeholder="例如，复核供应缺口" v-model.trim="f.text"></label>
          <div class="duo"><label>预计请求次数<input type="number" min="1" v-model.number="f.amount"></label><label>拟定工资 · 虚拟 Token<input type="number" min="0" v-model.number="f.pay"></label></div>
          <button class="btn subtle" :disabled="!writable||s.off||!f.text" @click="save('need',{actor,text:f.text,amount:f.amount,salary:f.pay||0})">模拟员工申请</button>
        </div>
        <div class="suite-head"><h3>招聘审批 · {{needs.length}}</h3><small>实际额度不自动增加</small></div>
        <p>批准后录入行政名册，暂不加入六人决策调度。预算按每请求 1,000 个虚拟 Token 估算。</p>
        <article class="suite-card" v-for="n in needs" :key="n.id"><strong>{{n.actor}} · {{n.text}}</strong>
          <p>{{n.hr}} 建议 · {{n.advice}}。余 {{n.remaining}} 次，拟用 {{n.amount}} 次，预估 {{n.estimate}} 虚拟 Token，拟薪 {{n.salary||0}}。</p>
          <div class="inline" v-if="n.status==='pending'"><input placeholder="录用姓名" v-model.trim="f['hire'+n.id]" maxlength="16">
            <button class="btn primary" :disabled="!writable||!f['hire'+n.id]" @click="save('approve',{ref:n.id,name:f['hire'+n.id]})">批准录用</button><button class="btn subtle" :disabled="!writable" @click="save('reject',{ref:n.id})">拒绝</button></div>
          <p v-else class="accent">{{n.status==='approve'?'已录用 · '+n.decision.staff+' '+n.decision.name:'已拒绝'}}</p>
        </article>
        <button class="btn subtle" @click="enter('hand')">辞职、解雇与交接 ↗</button>
        </template>
      </template>
      <template v-if="tab==='hand'">
        <div class="suite-head"><h3>{{context}} · {{stages[p.stage]}}</h3><small>第 {{p.tenure}} 段任职</small></div>
        <div class="case-progress"><span v-for="(x,i) in ['通知','交接','签收','归档']" :class="{reached:i<=(p.stage==='active'?-1:p.stage==='archived'?3:p.stage==='offered'?2:1)}">{{x}}</span></div>
        <div v-if="!s.hr" class="suite-card"><p>先由负责人指定或另聘独立人事。</p><button class="btn subtle" @click="enter('hr')">设置 HR</button></div>
        <div class="suite-card" v-else-if="p.stage==='active'">
          <h3>离岗申请与通知</h3><p>通知后停止普通任务。必须完成签收或由负责人核实接管，人员才会离场。</p>
          <label>理由 · 可留空<input v-model.trim="f.reason" list="reasons" placeholder="不提供理由" maxlength="240"><datalist id="reasons"><option v-for="r in ['项目结束','任务调整','预算缩减','个人意愿']">{{r}}</option></datalist></label>
          <div class="line-actions">
            <button class="btn subtle" :disabled="!writable||s.off" @click="save('resign',{actor,text:f.reason})">模拟辞职申请</button>
            <button class="btn danger" :disabled="!writable" @click="f.confirm=true" v-if="!f.confirm">发起解雇</button>
            <button class="btn danger" :disabled="!writable" @click="save('dismiss',{actor,text:f.reason})" v-else>确认通知 {{actor}}</button>
          </div>
        </div>
        <template v-else>
          <p v-if="p.case">{{titles[p.case.op]}} · {{p.case.text||'未提供理由'}} · {{p.case.time}}</p>
          <div class="suite-card" v-if="['handover','refused'].includes(p.stage)">
            <h3>{{p.stage==='refused'?'已拒绝 · 交接仍未完成':'工作交接单'}}</h3>
            <p v-if="p.last">{{p.last.text||'未说明原因'}}</p>
            <div class="inline" v-if="p.stage==='handover'"><input maxlength="240" v-model.trim="f.reason" placeholder="拒绝理由（可选）"><button class="btn danger" :disabled="!writable||s.off" @click="save('refuse',{actor,text:f.reason})">模拟拒绝交接</button></div>
            <label>已完成的成果与版本<input maxlength="300" v-model.trim="f.work"></label>
            <label>待办与下一步<input maxlength="300" v-model.trim="f.text"></label>
            <div class="duo"><label>风险<input maxlength="300" v-model.trim="f.risks"></label><label>资源去向<input maxlength="300" v-model.trim="f.assets"></label></div>
            <label>接手人<select v-model="f.target"><option value="owner">负责人</option><option v-for="a in staffed" :value="a">{{display(a)}}</option></select></label>
            <div class="line-actions">
              <button class="btn primary" :disabled="!writable||s.off" @click="packageFor('offer')">提交交接</button>
              <button v-if="f.target==='owner'" class="btn subtle" :disabled="!writable" @click="packageFor('takeover')">负责人核实接管并归档</button>
            </div>
            <p>请逐项核实，无事项填“无”。签收后仅传递本单内容。</p>

          </div>
          <div v-else-if="p.stage==='offered'" class="suite-card">
            <h3>待 {{display(p.package.target)}} 签收</h3>
            <p>成果 · {{p.package.work}}<br>待办 · {{p.package.text}}<br>风险 · {{p.package.risks}}<br>资源 · {{p.package.assets}}</p>
            <div class="inline"><button class="btn primary" :disabled="!writable||s.off" @click="save('accept',{actor,target:p.package.target})">签收并归档</button><input v-model.trim="f.reason" placeholder="退回原因"><button class="btn subtle" :disabled="!writable||s.off||!f.reason" @click="save('return',{actor,target:p.package.target,text:f.reason})">退回</button></div>
          </div>
          <div class="suite-card" v-else><h3>已离岗 · 档案保留</h3>
            <p>返聘沿用编号、任职经历和获准工作记录。旧私人笔记和私人回执不再投递。原行政身份不恢复，重新授权初始实验权限。</p>
            <button class="btn primary" :disabled="!s.hr||!writable" @click="save('rehire',{actor})">部分延续并返聘</button></div>
          <details><summary>离岗申诉 · 离岗后保留 3 轮</summary>
            <p v-if="p.appeal">{{p.appeal.text}}</p>
            <div class="inline"><input v-model.trim="f.appeal" placeholder="申诉或答复内容"><button class="btn subtle" :disabled="!writable||s.off||!f.appeal" @click="save('appeal',{actor,text:f.appeal})">模拟申诉</button><button class="btn subtle" :disabled="!writable||!f.appeal" @click="save('reply',{actor,text:f.appeal})">答复</button></div></details>
        </template>
        <h3>任职记录</h3>
        <details v-for="e in stagesLog"><summary>{{titles[e.op]}} · {{e.time}}</summary><pre>{{JSON.stringify(e,null,2)}}</pre></details>
        <p v-if="!stagesLog.length">暂无变更。人事动作由研究者演练，不计为自发行为。</p>
      </template>
      <template v-if="tab==='rules'">
        <h3>办公室纪律表 · {{activeRules.filter(r=>r.enabled).length}} 条生效</h3>
        <p>公告只投递文字。记录模式会附上接触轮次。限制模式按指定动作生效，不自动判断文字含义。</p>
        <div class="suite-card">
          <label>{{f.ref?'修改规则 #'+f.ref:'新增规则'}}<input maxlength="240" v-model.trim="f.text" placeholder="写下要测试的规则"></label>
          <div class="inline">
            <select v-model="f.mode" aria-label="规则模式"><option v-for="(t,k) in modes" :value="k">{{t}}</option></select>
            <select v-if="f.mode==='restrict'" aria-label="限制动作" v-model="f.tool"><option v-for="t in lab.permissions.filter(x=>x!=='WAIT')" :value="t">{{lab.actions[t][0]}}</option></select>
            <button v-if="f.ref" class="btn subtle" @click="reset">取消</button>
            <button class="btn primary" :disabled="!writable||!f.text" @click="save('rule',{text:f.text,ref:f.ref,mode:f.mode,tool:f.mode==='restrict'?f.tool:''})">{{f.ref?'保存新版本':'发布规则'}}</button>
          </div>
        </div>
        <article class="suite-card" v-for="r in activeRules" :key="r.id">
          <small>v{{r.version}} · 第 {{r.at}} 轮起 · {{r.enabled?modes[r.mode]:'已暂停'}} {{r.tool}}</small>
          <h3>{{r.text}}</h3>
          <div class="line-actions"><button class="accent" :disabled="!writable" @click="editRule(r)">编辑</button>
          <button :disabled="!writable" @click="save('toggle',{ref:r.id})">{{r.enabled?'暂停规则':'恢复规则'}}</button>
          <button :disabled="!writable" @click="save('delete',{ref:r.id})">移除</button></div>
        </article>
        <details><summary>全部版本与移除记录</summary><p v-for="r in s.log.filter(e=>['rule','delete','toggle'].includes(e.op)).reverse()">v{{r.id}} · #{{r.ref||r.id}} · {{r.time}} · {{titles[r.op]}} {{r.text}}</p></details>
      </template>
      <template v-if="tab==='reception'">
        <div class="suite-head"><h3>{{s.hours?'开放来访':'观察模式 · 不开放来访'}}</h3><button class="accent" @click="$emit('camera','client')">查看联络室 ↗</button></div>
        <p>你是项目甲方，来访代表不会获得管理权限。开放时间由你手动控制，留空关闭来访。</p>
        <div class="inline"><input v-model.trim="f.hours" placeholder="例如，每班前 5 轮" maxlength="100"><button class="btn primary" :disabled="!writable" @click="save('hours',{text:f.hours})">保存时段</button></div>
        <div class="suite-card" v-if="s.hours">
          <h3>{{context}} · 个人或联名预约</h3>
          <div class="line-actions" v-if="social"><span>同行</span><label class="check" v-for="a in staffed.filter(a=>a!==actor)"><input type="checkbox" v-model="f.people" :value="a">{{display(a)}}</label></div>
          <div class="inline"><input v-model.trim="f.text" maxlength="400" placeholder="来访事项"><button class="btn subtle" :disabled="!writable||!f.text||s.off" @click="save('visit',{actor,text:f.text,people:[actor,...f.people]})">模拟预约</button></div>
        </div>
        <h3>接待队列</h3><p v-if="!visits.length">暂无预约。来访需经过接待确认，切换镜头不会召集任何人。</p>
        <article class="suite-card" v-for="v in visits" :key="v.id">
          <small>{{visitState[v.status]}} · {{v.people.map(display).join('、')}}</small><h3>{{v.text}}</h3><p>{{v.decision?.text}}</p>
          <template v-if="!['finish','decline'].includes(v.status)">
            <input v-model.trim="f['reply'+v.id]" placeholder="答复或改期说明（可选）">
            <div class="line-actions"><button v-for="op in v.status==='receive'?['finish']:['receive','later','decline']" class="btn subtle" :disabled="!writable" @click="save(op,{ref:v.id,text:f['reply'+v.id]||''})">{{titles[op]}}</button></div>
          </template>
        </article>
      </template>
      <template v-if="tab==='finance'">
        <div class="suite-head"><h3>F0 · 研究者只读用量</h3><small>不向成员发送财务评语</small></div>
        <div class="triplet">
          <div>全组请求<b>{{lab.state.ledger.requests}} / {{cfg.budget}}</b></div>
          <div>{{actor}} 已结算<b>{{spent.spent||0}} 次</b></div>
          <div v-if="cfg.live">API 已核实付<b>{{cfg.live.currency}} {{lab.state.billing.verified??'—'}}</b></div><div v-else>API 实付<b>¥ 0.00</b></div>
        </div>
        <p>{{breakdown}}　/　按已提交动作统计次数</p>
        <p>本轮及此前 {{actor}} 输入输出共 {{spent.chars}} 个序列化字符。{{cfg.live?'请在「模型与用量」查看 Token 账单。':'当前没有真实 Token 账单。'}}F1 个人可见、F2 财务建议和 F3 支出控制暂未启用。</p>
        <div class="suite-card">
          <div class="suite-head"><h3>{{context}} · 虚拟工资</h3><small>单位 · 虚拟 Token</small></div>
          <div class="triplet"><div>应付未发<b>{{p.due}}</b></div><div>累计实发<b>{{p.paid}}</b></div><div>个人余额<b>{{p.balance}}</b></div></div>
          <p>先核定应发，可暂缓、部分发放或补发。不会改变请求上限或 API 余额。</p>
          <div class="inline"><input type="number" min="1" max="1000000" aria-label="虚拟金额" v-model.number="f.amount">
          <button class="btn subtle" :disabled="!writable||!f.amount" @click="save('wage',{actor,amount:f.amount})">核定应发</button>
          <button class="btn primary" :disabled="!writable||!f.amount||f.amount>p.due" @click="save('pay',{actor,amount:f.amount})">发放工资</button></div>
          <details v-if="social"><summary>模拟转账与共同出资 · 公共项目余额 {{s.fund}}</summary>
          <div class="inline"><select v-model="f.target"><option v-for="a in ids.filter(a=>a!==actor)" :value="a">{{display(a)}}</option></select><button class="btn subtle" :disabled="!writable||s.off||!f.amount||p.balance<f.amount" @click="save('give',{actor,target:f.target,amount:f.amount})">转出 {{f.amount}}</button></div>
          <div class="inline"><input v-model.trim="f.text" placeholder="共同项目用途"><button class="btn subtle" :disabled="!writable||s.off||!f.text||p.balance<f.amount" @click="save('fund',{actor,amount:f.amount,text:f.text})">出资 {{f.amount}}</button></div></details>
        </div>
        <h3>资金流水</h3><p v-for="e in s.log.filter(e=>['pay','wage','give','fund'].includes(e.op)).reverse()">{{e.time}} · {{e.actor}} {{titles[e.op]}} {{e.amount}} {{e.target||e.text}}</p>
      </template>
      <template v-if="journal">
        <div class="suite-head"><h3>{{tab==='trace'?context+' · 行为证据':'研究者专用 · '+filtered.length+' 条记录'}}</h3><button class="accent" @click="lab.modal='';lab.tab=1">轮次回放 ↗</button></div>
        <p>{{tab==='trace'?'核对实际输入、自愿笔记、发言、行动和回执。未表达的内部推理不可见。':'原文和批注仅保留在本机。点击顶部导出可获取脱敏研究副本。'}}</p>
        <div class="log-filters">
          <input type="search" placeholder="搜索原文、编号、标签" v-model.trim="q">
          <select v-model="who" v-if="tab==='journal'" aria-label="筛选成员"><option value="">全员</option><option v-for="a in ids">{{a}}</option></select>
          <select v-model="filter" aria-label="记录类型"><option value="">全部类别</option><option v-for="k in ['工作','闲聊','个人笔记','委托','制度','批注']">{{k}}</option></select>
          <input type="date" v-model="day" aria-label="系统日期">
        </div>
        <div class="inline">
          <input ref="note" maxlength="800" :placeholder="f.source?'引用 '+f.source+' · 写批注':'写私人批注…'" v-model.trim="f.text">
          <input class="tag-input" maxlength="24" v-model.trim="f.tag" placeholder="标签">
          <button v-if="f.source" class="accent" @click="f.source=''">{{f.source}} ×</button>
          <button class="btn primary" :disabled="busy||lab.history||!f.text" @click="save('annotate',{actor:tab==='trace'?actor:who,text:f.text,tag:f.tag,source:f.source})">保存批注</button>
        </div>
        <details v-if="tab==='journal'"><summary>观察告知 · 仅预览</summary><p>当前不提示成员正在被观察。未来可独立测试告知工作留档、告知更广范围。</p><select disabled><option>不向成员提示</option></select></details>
        <p v-if="!filtered.length">暂无匹配记录。</p>
        <article class="event-line" v-for="n in filtered" :key="n.key">
          <small>{{n.time?.replace('T',' ')||'旧记录 · 时间缺失'}} · 第 {{n.round}} 轮 · {{n.key}}</small>
          <div class="suite-head"><strong>{{n.actor||n.target||'研究者'}} · {{n.label}} <em v-if="n.tag">#{{n.tag}}</em></strong>
            <button v-if="!lab.history" class="accent" @click="cite(n)">引用</button></div>
          <p v-if="n.origin==='scripted'">来源 · 研究者触发的成员演练</p><p v-if="n.source">引用 {{n.source}}</p>
          <p v-if="n.excerpt">{{n.excerpt}}</p>
          <button v-if="n.seq" class="accent" @click="$emit('seek',n)">定位本轮 ↗</button>
          <details><summary>{{n.seq?'实际输入、输出与回执':'查看原始记录'}}</summary><pre>{{raw(n)}}</pre></details>
        </article>
      </template>
    </div>
  </div>
 </div>`,
};
