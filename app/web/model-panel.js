// 连接状态只读本机缓存。只有手动连接或刷新时才查服务商，密钥不进入组件状态。
const states = {
  ok: '已响应',
  reserved: '待派发',
  pending: '已发出',
  lost: '结果缺失',
  timeout: '超时',
  invalid: '动作无效',
  late: '迟到',
  remote_error: '请求失败',
};
export const ModelPanel = {
  props: ['lab', 'fetcher'],
  data() {
    return {
      account: {},
      busy: false,
      remember: false,
      error: '',
      model: '',
      currency: '',
      who: '',
      turn: '',
      recent: false,
      now: Date.now(),
      states,
      amount: {},
      confirming: null,
    };
  },
  computed: {
    state() {
      return this.lab.state;
    },
    live() {
      return this.lab.cfg.live;
    },
    bill() {
      return this.state.billing;
    },
    items() {
      return (this.bill?.items || [])
        .filter(
          (r) =>
            (!this.who || r.actor === this.who) &&
            (!this.turn || r.turn === Number(this.turn)) &&
            (!this.recent || Date.parse(r.sent) >= this.now - 60000),
        )
        .reverse();
    },
    writable() {
      return !this.lab.history && ['paused', 'done', 'review'].includes(this.state.phase);
    },
  },
  mounted() {
    this.load();
    this.timer = setInterval(() => {
      this.now = Date.now();
    }, 2000);
  },
  beforeUnmount() {
    clearInterval(this.timer);
  },
  watch: {
    'state.version'() {
      this.load();
      this.confirming = null;
    },
  },
  methods: {
    async load() {
      if (this.busy) return;
      try {
        const a = await this.fetcher('/api/provider');
        if (!this.busy) this.applyAccount(a);
      } catch (e) {
        this.error = e.message;
      }
    },
    applyAccount(a) {
      this.account = a;
      if (!a.models.includes(this.model)) this.model = a.models[0] || '';
      if (!a.balances?.some((b) => b.currency === this.currency))
        this.currency = a.balances?.[0]?.currency || '';
    },
    async operate(op) {
      if (this.busy) return;
      this.busy = true;
      this.error = '';
      this.confirming = null;
      const data = { op };
      if (op === 'connect') {
        data.secret = this.$refs.secret.value.trim();
        this.$refs.secret.value = '';
        data.remember = this.remember;
        this.remember = false;
      }
      try {
        const a = await this.fetcher('/api/provider', data);
        if (!a.opened) this.applyAccount(a);
      } catch (e) {
        this.error = e.message;
      } finally {
        this.busy = false;
        if (this.error) await this.load();
      }
    },
    // 只建新实验。既有离线数据和世界配置不因成功连接而改变。
    create(n) {
      this.lab.newRun();
      Object.assign(this.lab.draft, {
        title: n === 1 ? 'DeepSeek · 单人试跑' : 'DeepSeek · 六人配送',
        members: n,
        limit: 1,
        budget: n,
        live: {
          model: this.model,
          currency: this.currency,
          price_date: '',
          hit: '',
          miss: '',
          output: '',
          cap: '',
          max_tokens: 1024,
        },
      });
    },
    time(s) {
      return s ? new Date(s).toLocaleString('zh-CN', { hour12: false }) : '—';
    },
    // 金额最多十四位小数。统一放大为整数再相加，筛选结果不引入浮点误差。
    subtotal(key) {
      const values = this.items.map((r) => r[key]).filter((v) => v != null);
      if (!values.length) return '—';
      const total = values
        .reduce((sum, v) => {
          const [units, fraction = ''] = v.split('.');
          return sum + BigInt(units + fraction.padEnd(14, '0'));
        }, 0n)
        .toString()
        .padStart(15, '0');
      const digits = total.slice(-14).replace(/0+$/, '');
      return total.slice(0, -14) + (digits ? '.' + digits : '');
    },
    total(key) {
      const values = this.items.map((r) => r[key]).filter((v) => v != null);
      return values.length ? values.reduce((a, b) => a + b, 0).toLocaleString() : '—';
    },
    // 确认金额和版本绑定，避免翻看其他账单时误将 0 当作实际扣费。
    async settle(r) {
      const data = this.confirming;
      if (this.busy || !this.writable || data?.request !== r.request) return;
      this.busy = true;
      this.error = '';
      try {
        await this.fetcher('/api/runs/' + this.state.id + '/reconcile', data);
        await this.lab.read(this.state.id);
        delete this.amount[r.request];
      } catch (e) {
        this.error = e.message;
      } finally {
        this.confirming = null;
        this.busy = false;
      }
    },
  },
  template: `
<section class="model-panel">
 <div class="suite-head"><h3>DeepSeek <span class="link-state" :class="{online:account.connected}">{{account.connected?'已连接':'未连接'}}</span></h3>
 <div class="model-links"><button @click="operate('platform')" :disabled="busy">开放平台 ↗</button><button @click="operate('prices')" :disabled="busy">官方价格 ↗</button></div></div>
 <div v-if="error||busy" role="status" class="suite-notice" :class="{bad:error}">{{error||'正在处理，请稍候…'}}</div>
 <form class="suite-card" v-if="!account.connected" @submit.prevent="operate('connect')" autocomplete="off">
 <label>API Key<div class="inline"><input ref="secret" type="password" autocomplete="off" spellcheck="false" aria-label="DeepSeek API Key" required maxlength="256" placeholder="sk-…" :disabled="busy"><button class="btn primary" :disabled="busy">连接并查余额</button></div></label>
 <label class="check" v-if="account.vault"><input type="checkbox" v-model="remember">保存到本机系统凭据库，替换此前保存的密钥</label>
 <p>默认只在本次会话使用。连接时查询模型与余额，不发送实验内容。外部链接在系统浏览器打开。</p>
 <button v-if="account.vault" type="button" class="accent" @click="operate('restore')" :disabled="busy">使用已保存的密钥</button>
 </form>
 <div class="suite-card" v-else>
 <div class="suite-head"><h3>账户余额</h3><small>{{account.checked?'查询于 '+time(account.checked)+(now-Date.parse(account.checked)>60000?' · 已超过 1 分钟':''):'余额未知'}}</small></div>
 <div v-for="b in account.balances" class="balance-row"><strong>{{b.currency}} {{b.total_balance}}</strong><span>充值余额 {{b.topped_up_balance}}　赠金 {{b.granted_balance}}</span></div>
 <div class="line-actions"><button class="btn subtle" :disabled="busy" @click="operate('refresh')">刷新余额与模型</button><button class="btn subtle" :disabled="busy" @click="operate('disconnect')">断开连接</button></div>
 <div v-if="account.available" class="inline"><select v-model="model" aria-label="模型"><option v-for="m in account.models">{{m}}</option></select>
 <select v-model="currency" aria-label="币种"><option v-for="b in account.balances">{{b.currency}}</option></select>
 <button class="btn primary" :disabled="busy" @click="create(1)">单人试跑</button><button class="btn subtle" :disabled="busy" @click="create(6)">六人实验</button></div>
 <p>{{account.available?'新建联网实验后，确认运行才会发出决策请求。':'账户不可用或余额未知，请核对后刷新。'}}</p>
 </div>
 <div v-if="account.vault" class="model-vault">
 <button v-if="confirming!=='forget'" :disabled="busy" @click="confirming='forget'">移除已保存的密钥</button>
 <template v-else>断开并删除系统凭据？ <button @click="confirming=null">取消</button> <button class="accent" @click="operate('forget')">确认删除</button></template>
 </div>
 <template v-if="live">
 <div class="suite-head"><h3>本实验账本 · {{live.currency}}</h3><small>{{live.model}} · 全程 {{bill.items.length}} / {{lab.cfg.budget}} 次（含预留）</small></div>
 <div class="triplet"><div>本地预算<b>{{live.cap}}</b></div><div>已有估算合计<b>{{bill.estimated??'—'}}</b></div><div>已核实付合计<b>{{bill.verified??'—'}}</b></div></div>
 <p>待处理 {{bill.inflight}} 笔 · 费用未知 {{bill.unknown}} 笔。两项合计各自统计，不能相加。余额为上次查询快照。</p>
 <details><summary>单价与限制 · {{live.price_date}} 手填</summary><p>每百万 Token（{{live.currency}}）　命中 {{live.hit}}　未命中 {{live.miss}}　输出 {{live.output}}<br>单次输出上限 {{live.max_tokens}} Token · {{live.protocol}}</p></details>
 <div class="inline"><select v-model="who" aria-label="按成员筛选账单"><option value="">所有成员</option><option v-for="a in Object.keys(state.office.people)">{{a}}</option></select>
 <input v-model="turn" type="number" min="1" max="100" placeholder="所有轮次" aria-label="按轮次筛选账单">
 <label class="check"><input type="checkbox" v-model="recent">最近 60 秒</label></div>
 <p>筛选结果 {{items.length}} 笔 · 已知输入 {{total('input')}} / 输出 {{total('output')}} Token<br>已知估算 {{subtotal('estimate')}}　已核实付 {{subtotal('actual')}}　待对账 {{items.filter(r=>r.sent&&r.actual===null).length}} 笔</p>
 <details v-for="r in items" :key="r.request" class="charge">
 <summary>{{r.actor}}　轮次 {{r.turn}}　{{states[r.status]||r.status}}　<span>{{r.actual!==null?'实付 '+r.actual:r.estimate!==null?'估算 '+r.estimate:r.sent?'费用待核':'预留 '+r.reserved}}</span></summary>
 <p>{{time(r.sent)}} · {{r.model||live.model}} · {{r.elapsed_ms??'—'}} ms<br>
 输入 {{r.input??'—'}}（命中 {{r.hit??'—'}} / 未命中 {{r.miss??'—'}}）　输出 {{r.output??'—'}}<br>
 预留 {{r.reserved}}　估算 {{r.estimate??'—'}}　核对时间 {{time(r.verified)}}<br>
 本机 {{r.request}}<br>服务商 {{r.provider_id||'未返回编号'}}</p>
 <template v-if="r.sent&&r.actual===null&&writable">
 <div v-if="confirming?.request===r.request" class="line-actions">
 已匹配官方账单，实付 {{live.currency}} {{confirming.actual}}，保存后不能修改。
 <button class="btn subtle" @click="confirming=null">返回</button><button class="btn primary" :disabled="busy" @click="settle(r)">确认入账</button></div>
 <form v-else class="inline" @submit.prevent="confirming={version:state.version,request:r.request,currency:live.currency,actual:amount[r.request],confirmed:true}">
 <input required inputmode="decimal" pattern="[0-9]{1,7}([.][0-9]{1,14})?" v-model.trim="amount[r.request]" :aria-label="'实付 '+live.currency" :placeholder="'官方实付金额 · '+live.currency">
 <button class="btn subtle" :disabled="busy">核对实付</button></form>
 </template></details>
 <p>仅在能逐笔匹配官方账单时登记，确认未收费才能填 0。虚拟工资与 API 费用分开记录。</p>
 </template>
 <div v-else class="suite-card"><h3>当前实验 · 离线模拟</h3><p>此实验继续使用本机脚本，不消耗 API 余额。联网实验的请求、Token 用量和费用会在这里按成员和轮次列出。</p></div>
</section>`,
};
