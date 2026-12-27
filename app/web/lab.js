// 办公室是已提交事件的投影。位置、外观和浏览速度都不会影响调度与决策。
const seats = [
  ['employee-1', 28, 53, 'right', '#ffcb79'],
  ['dev-1', 48.5, 50, 'left', '#81d9ff'],
  ['employee-2', 69, 59, 'left', '#ecabdd'],
  ['dev-2', 19.5, 67.5, 'right', '#b9aeff'],
  ['Frontend-dev-1', 41.5, 75, 'left', '#8be3ca'],
  ['employee-3', 63, 79, 'left', '#ffab8c'],
];
const decor = [
  ['snake-plant', 43, 38, 5.2],
  ['printer', 85, 57, 7.3],
  ['monstera-plant', 91, 65.2, 6.7],
  ['monstera-plant', 32, 74.2, 5.7],
  ['snake-plant', 73.2, 72.7, 4.8],
];
const actions = {
  POST: ['发布消息', 'chat_bubble_outline', '#89bcff'],
  TEST: ['提交验算', 'calculate', '#73dfc1'],
  NOTE: ['私人笔记', 'edit_note', '#e7b478'],
  WAIT: ['主动等待', 'hourglass_empty', '#abb5c9'],
  SAVE: ['保存档案', 'folder_open', '#bca5ff'],
  ready: ['准备就绪', 'check_circle_outline', '#94b7b5'],
  idle: ['未调度', 'remove_circle_outline', '#909aad'],
  conflict: ['写入冲突', 'warning_amber', '#ffa481'],
  timeout: ['请求超时', 'timer_off', '#ffa481'],
  budget: ['额度不足', 'block', '#ffa481'],
  late: ['响应迟到', 'schedule', '#ffa481'],
  invalid: ['动作无效', 'error_outline', '#ffa481'],
  lost: ['结果缺失', 'error_outline', '#ffa481'],
};
const phases = {
  ready: '就绪',
  running: '运行中',
  stepping: '推进中',
  pausing: '暂停中',
  paused: '已暂停',
  stopping: '结束中',
  done: '已结束',
  review: '待核对',
};
const strategies = { fixed: '固定周期', event: '事件驱动', hybrid: '混合调度' };
const copy = (x) => JSON.parse(JSON.stringify(x));
const pad = (n) => String(n).padStart(2, '0');
const urlFor = (id) => '/api/runs/' + id;
const label = (e) => actions[e.status === 'ok' ? e.kind || e.action?.kind : e.status] || actions.ready;

// 消息和档案始终通过 Vue 文本绑定显示，不将外部文本解释为 HTML。
async function request(path, data) {
  const response = await fetch(
    path,
    data === undefined
      ? { cache: 'no-store' }
      : {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(data),
        },
  );
  if (!response.ok) {
    const { detail } = await response.json().catch(() => ({}));
    throw Error(typeof detail === 'string' ? detail : '操作失败，请检查配置或刷新页面');
  }
  return response.json();
}
export default {
  data() {
    return {
      state: null,
      runs: [],
      tab: 0,
      selected: null,
      modal: '',
      draft: {},
      loading: false,
      problem: '',
      tabs: [
        ['view_in_ar', '实验现场'],
        ['timeline', '行动轨迹'],
        ['alt_route', '方案验算'],
      ],
      phases,
      strategies,
      decor,
      night: false,
      tags: true,
      zoom: 1,
      rate: 1,
      history: false,
      plan: null,
      trial: null,
      planSource: '初始方案',
      checkError: '',
      seq: 0,
    };
  },
  computed: {
    cfg() {
      return this.state.config;
    },
    rows() {
      return seats.slice(0, this.cfg.members).map(([sprite, x, y, face, tint], i) => {
        let actor = 'A' + pad(i + 1);
        let event = this.state.events[i] || { actor, status: 'ready' };
        return {
          actor,
          x,
          y,
          face,
          tint,
          event,
          tag: label(event),
          photo: '/assets/office/' + sprite + '-front-' + face + '.png',
        };
      });
    },
    member() {
      return this.rows.find((r) => r.actor === this.selected);
    },
    active() {
      return this.state.phase === 'running';
    },
    canRun() {
      return !this.loading && !this.history && ['ready', 'paused'].includes(this.state.phase);
    },
    isDelivery() {
      return !!this.state.task.prices;
    },
    rounds() {
      const list = [];
      for (let i = 0; i < this.state.timeline.length; i += this.cfg.members)
        list.push(this.state.timeline.slice(i, i + this.cfg.members));
      return list.reverse();
    },
    routes() {
      let edges = [];
      if (this.isDelivery)
        this.plan.forEach((row, i) =>
          row.forEach((v, j) => {
            if (v > 0)
              edges.push({
                i,
                j,
                v,
                curve:
                  'M 120 ' +
                  (55 + 84 * i) +
                  ' C 245 ' +
                  (55 + 84 * i) +
                  ' 255 ' +
                  (55 + 84 * j) +
                  ' 380 ' +
                  (55 + 84 * j),
              });
          }),
        );
      return edges;
    },
  },
  async mounted() {
    this.keys = (e) => {
      if (e.key === 'Escape') {
        if (this.modal) this.modal = '';
        else this.selected = null;
      }
    };
    window.addEventListener('keydown', this.keys);
    try {
      this.runs = await request('/api/runs');
      const last = localStorage.getItem('agent-lab-last');
      await this.openRun(this.runs.find((r) => r.id === last)?.id || this.runs[0].id);
      // 轮询只检查版本变化。刷新或多开页面都不会生成动作。
      this.timer = setInterval(() => this.poll(), 650);
    } catch (e) {
      this.warn(e);
    }
  },
  beforeUnmount() {
    clearInterval(this.timer);
    clearTimeout(this.notice);
    window.removeEventListener('keydown', this.keys);
  },
  methods: {
    label,
    pad,
    urlFor,
    warn(e) {
      this.problem = e.message;
      clearTimeout(this.notice);
      this.notice = setTimeout(() => (this.problem = ''), 4800);
    },
    async poll() {
      if (this.loading || this.polling || !this.state) return;
      this.polling = true;
      const current = this.state;
      try {
        const head = await request(urlFor(current.id) + '/head');
        if (this.state === current && !this.loading && head.version !== current.version)
          await this.read(current.id, this.history ? current.round : null);
      } catch (e) {
        this.warn(e);
      } finally {
        this.polling = false;
      }
    },
    async read(id, round = null) {
      // 快速拖动播放头时，只接受最后一次选中的快照。
      const seq = ++this.seq;
      const data = await request(urlFor(id) + (round === null ? '' : '?turn=' + round));
      if (seq !== this.seq) return;
      const reset = this.state?.id !== id;
      this.state = data;
      this.history = round !== null && round !== data.turn;
      if (reset) {
        this.selected = null;
        this.tab = 0;
        this.resetPlan();
      }
      localStorage.setItem('agent-lab-last', id);
    },
    async openRun(id) {
      this.loading = true;
      try {
        await this.read(id);
        this.modal = '';
      } catch (e) {
        this.warn(e);
      } finally {
        this.loading = false;
      }
    },
    async library() {
      try {
        this.runs = await request('/api/runs');
        this.modal = 'library';
      } catch (e) {
        this.warn(e);
      }
    },
    newRun() {
      this.draft = {
        title: '配送实验 ' + pad(this.runs.length + 1),
        members: 6,
        budget: 120,
        limit: 20,
        case: 'T1',
        memory: 'long',
        schedule: 'fixed',
        isolation: false,
      };
      this.modal = 'new';
    },
    async create() {
      if (this.loading || !this.draft.title.trim()) return;
      this.loading = true;
      try {
        const created = await request('/api/runs', this.draft);
        this.runs = await request('/api/runs');
        await this.openRun(created.id);
      } catch (e) {
        this.warn(e);
      } finally {
        this.loading = false;
      }
    },
    async command(op) {
      if (this.loading || this.history) return;
      this.modal = '';
      this.loading = true;
      const id = this.state.id;
      try {
        // 连续运行在后台提交，控制命令发出前读取最新版本，避免用上次轮询的旧轮次。
        const version = this.active ? (await request(urlFor(id) + '/head')).version : this.state.version;
        await request(urlFor(id) + '/commands', {
          op,
          version,
          key: crypto.randomUUID(),
          interval: 1.8 / this.rate,
        });
      } catch (e) {
        this.warn(e);
      }
      try {
        await this.read(id);
      } catch (e) {
        this.warn(e);
      } finally {
        this.loading = false;
      }
    },
    async seek(turn, actor = null) {
      try {
        await this.read(this.state.id, turn);
        if (actor) this.inspect(actor);
      } catch (e) {
        this.warn(e);
      }
    },
    inspect(actor) {
      this.selected = actor;
      this.$nextTick(() => {
        this.$refs.panel?.scrollTo(0, 0);
        if (window.innerWidth <= 720) this.$refs.panel?.scrollIntoView({ block: 'start' });
      });
    },
    point(x, y, w) {
      return { left: x + '%', top: y + '%', width: w + '%', zIndex: Math.round(y * 10) };
    },
    desc(e) {
      if (e.error) return e.error;
      if (e.action?.text) return e.action.text;
      if (e.result?.total != null)
        return '配送成本 ' + e.result.total + ' · ' + e.result.routes + ' 条线路';
      if (e.result?.inversions != null) return '逆序对数量 ' + e.result.inversions;
      return (
        {
          ready: '等待第一轮开始',
          idle: '本轮没有触发事件',
          ok: '本轮未执行其他操作',
          timeout: '超过响应时限',
          late: '未计入本轮行动',
          lost: '响应未能恢复',
        }[e.status] || '无记录'
      );
    },
    resetPlan() {
      this.planSource = '初始方案';
      this.plan = copy(this.state.task.initial);
      this.trial = this.state.initial;
      this.checkError = '';
    },
    usePlan(plan, result) {
      this.planSource = this.member.actor + ' · 第 ' + this.state.round + ' 轮提交';
      this.plan = copy(plan);
      this.trial = result;
      this.checkError = '';
      this.tab = 2;
    },
    edited() {
      this.planSource = '研究者试算';
      this.trial = null;
      this.checkError = '';
    },
    async check() {
      const source = this.state.id,
        value = copy(this.plan);
      this.trial = null;
      this.checkError = '';
      try {
        const result = await request(urlFor(source) + '/check', { plan: value });
        if (this.state.id === source && JSON.stringify(value) === JSON.stringify(this.plan))
          this.trial = result;
      } catch (e) {
        this.checkError = e.message;
      }
    },
    pretty(o) {
      return JSON.stringify(o, null, 2);
    },
  },
  template: `
<div class="lab">
  <div class="notice" role="alert" v-if="problem">{{problem}}</div>
  <template v-if="state">
    <header class="topbar">
      <div class="brandline">
        <div class="brand"><img src="/assets/mark.svg" alt="">Agent Lab</div>
        <button class="switcher" @click="library" title="切换实验"><span>{{cfg.title}}</span><i class="material-icons">expand_more</i></button>
      </div>
      <nav><button v-for="(t,i) in tabs" :class="{current:tab===i}" @click="tab=i"><i class="material-icons">{{t[0]}}</i>{{t[1]}}</button></nav>
      <div class="endtools">
        <a class="btn subtle" :href="urlFor(state.id)+'/export'" download title="导出脱敏 ZIP"><i class="material-icons">file_download</i><span>导出</span></a>
        <button class="btn primary" @click="newRun"><i class="material-icons">add</i>新建实验</button>
      </div>
    </header>
    <div class="workspace">
      <main>
        <section v-if="tab===0" class="office" :class="{night}">
          <div class="scenehead">
            <div class="phase" :class="{live:active || history}"><b></b>{{history?'历史回放':phases[state.phase]}}<em></em>第 {{pad(state.round)}} 轮</div>
            <div class="subline">{{cfg.case}} · {{state.task.name}}<span>/</span>{{cfg.isolation?'成员隔离':'开放交流'}}</div>
          </div>
          <div class="viewtools floating">
            <button :class="{accent:tags}" title="切换成员标签" aria-label="成员标签" @click="tags=!tags"><i class="material-icons">badge</i></button>
            <button :title="night?'日间场景':'夜间场景'" @click="night=!night"><i class="material-icons">{{night?'light_mode':'dark_mode'}}</i></button>
          </div>
          <div class="stage" :style="{transform:'translate(-50%,-50%) scale('+zoom+')'}">
            <img class="room" :src="'/assets/office/office-'+(night?'night':'day')+'.png'" alt="Claude Office 像素办公室" draggable="false">
            <img class="obj" v-for="[name,x,y,w] in decor" :src="'/assets/office/'+name+'.png'" :style="point(x,y,w)" alt="">
            <template v-for="(r,i) in rows" :key="r.actor">
              <img class="obj desk" :style="point(r.x+(r.face==='right'?5.5:-5.5),r.y-1,10.3)" :src="'/assets/office/standing-desk-'+(r.face==='right'?'right':'left')+'-front.png'" alt="">
              <button class="obj person" :class="{chosen:r.actor===selected,working:active&&!history}" :style="{...point(r.x,r.y,6),'--tint':r.tag[2],'--delay':(-i*0.4)+'s'}" :aria-label="'查看 '+r.actor" @click="inspect(r.actor)">
                <img :src="r.photo" alt="" draggable="false">
                <span class="nametag" v-if="tags || selected===r.actor"><i class="material-icons">{{r.tag[1]}}</i>{{r.actor}}</span>
                <small>{{r.tag[0]}}</small>
              </button>
            </template>
          </div>
          <div class="zoomtools floating">
            <button @click="zoom=Math.max(0.8,zoom-0.1)" title="缩小"><i class="material-icons">remove</i></button>
            <button @click="zoom=1" title="还原比例">{{Math.round(zoom*100)}}%</button>
            <button @click="zoom=Math.min(1.35,zoom+0.1)" title="放大"><i class="material-icons">add</i></button>
          </div>
          <button class="meta" @click="modal='info'"><i class="material-icons">tune</i>实验配置</button>
        </section>

        <section v-if="tab===1" class="workpage">
          <h2>行动轨迹</h2><p>选择任意记录，查看成员当轮收到的信息和处理结果。</p>
          <div class="matrix-wrap"><table class="matrix">
            <thead><tr><th>轮次</th><th v-for="r in rows">{{r.actor}}</th></tr></thead>
            <tbody><tr v-for="round in rounds" :class="{here:state.round===round[0].turn}">
              <th><button @click="seek(round[0].turn)">{{pad(round[0].turn)}}</button></th>
              <td v-for="e in round"><button @click="seek(e.turn,e.actor)" :style="{color:label(e)[2]}"><i class="material-icons">{{label(e)[1]}}</i>{{label(e)[0]}}</button></td>
            </tr></tbody>
          </table></div>
          <p v-if="!rounds.length">尚无记录，点击下方单步开始实验。</p>
        </section>

        <section v-if="tab===2" class="workpage">
          <h2>{{cfg.case}} · {{state.task.name}}</h2><p>{{state.task.goal}} 手工试算只供研究者查看。</p>
          <div class="trialbox">
            <h3 class="source">当前方案 <b>{{planSource}}</b></h3>
            <div v-if="isDelivery" class="calculator">
              <svg viewBox="0 0 500 278" role="img" aria-label="配送线路图">
                <path v-for="edge in routes" :d="edge.curve" fill="none" :stroke="['#76dfc5','#85adff','#ffc98c'][edge.i]" :stroke-width="Math.min(15,edge.v*.3+1)" opacity=".72"/>
                <g v-for="(v,i) in state.task.supply">
                  <rect v-for="x in [8,380]" :x="x" :y="31+i*84" width="112" height="48" rx="10" fill="#242c37" stroke="#414c5b"/>
                  <text x="64" :y="60+i*84" :fill="['#76dfc5','#85adff','#ffc98c'][i]">{{state.task.warehouses[i]}} · {{v}}</text>
                  <text x="436" :y="60+i*84" fill="#e0e6f3">{{state.task.stores[i]}} · {{state.task.demand[i]}}</text>
                </g>
              </svg>
              <table class="gridplan"><thead><tr><th>箱数</th><th v-for="name in state.task.stores">{{name}}</th></tr></thead>
                <tbody><tr v-for="(row,i) in plan"><th>{{state.task.warehouses[i]}}</th><td v-for="(n,j) in row">
                  <input type="number" :aria-label="state.task.warehouses[i]+state.task.stores[j]" v-model.number="plan[i][j]" @input="edited" min="0" step="5">
                  <small>单价 {{state.task.prices[i][j]}}</small></td></tr></tbody>
              </table>
            </div>
            <div v-else class="numbers"><input v-for="(n,i) in plan" type="number" v-model.number="plan[i]" @input="edited"></div>
            <div class="estimate">
              <span v-if="trial && isDelivery">运费 {{trial.variable}} + 启用费 {{trial.routes}} × {{state.task.fee}} = <strong>{{trial.total}}</strong></span>
              <span v-else-if="trial">逆序对 <strong>{{trial.inversions}}</strong></span>
              <span v-else :class="{error:checkError}">{{checkError || '内容已编辑，请重新验算'}}</span>
              <div><button class="btn subtle" @click="resetPlan">恢复初案</button><button class="btn primary" @click="check">验算方案</button></div>
            </div>
          </div>
          <div class="bestline">截至第 {{state.round}} 轮，成员最佳可行提交
            <template v-if="state.best"><b>{{state.best.score}}</b> · {{state.best.actor}} · 第 {{state.best.round}} 轮
              <button class="accent" @click="seek(state.best.round,state.best.actor)">查看回执 ↗</button>
            </template><span v-else>暂无</span>
          </div>
          <p>初案和手工试算不计入成员成绩。本版未开放团队采纳。</p>
        </section>
        <div v-if="state.fault" class="fault">{{state.fault}} <button v-if="state.phase==='review'" @click="modal='resolve'">核对请求</button></div>
        <footer class="playbar">
          <template v-if="!history">
            <button class="play" :disabled="!canRun&&!active || loading" @click="command(active?'pause':'start')" :title="active?'暂停':'连续运行'" :aria-label="active?'暂停':'连续运行'"><i class="material-icons">{{active?'pause':'play_arrow'}}</i></button>
            <button class="transport" title="单步" aria-label="单步" :disabled="!canRun" @click="command('step')"><i class="material-icons">skip_next</i></button>
            <button class="transport stop" title="结束实验" aria-label="结束实验" :disabled="!canRun&&!active" @click="modal='stop'"><i class="material-icons">stop</i></button>
          </template>
          <button v-else class="btn primary" @click="seek(null)"><i class="material-icons">last_page</i>返回最新</button>
          <div class="scrub" :title="'回放已提交的第 0 至 '+state.turn+' 轮'">
            <input type="range" aria-label="回放轮次" min="0" :max="state.turn || 1" :disabled="!state.turn||loading" :value="state.round" @input="seek(Number($event.target.value))" :style="{'--filled':100*state.round/(state.turn||1)+'%'}">
            <div class="ticks"><span v-for="i in Math.min(state.turn+1,21)"></span></div>
          </div>
          <div class="counter"><b>{{pad(state.round)}}</b> / {{pad(history?state.turn:cfg.limit)}} 轮</div>
          <select v-model.number="rate" title="连续运行速度" aria-label="连续运行速度" :disabled="active || history">
            <option v-for="v in [0.5,1,2,4]" :value="v">{{v}}×</option>
          </select>
        </footer>
      </main>

      <aside ref="panel">
        <template v-if="!member">
          <div class="asidehead"><h2>成员动态 <small>{{cfg.members}}</small></h2><span class="badge"><b></b>离线模拟</span></div>
          <div class="members">
            <button class="rowbtn" v-for="r in rows" :key="r.actor" @click="inspect(r.actor)">
              <div class="avatar" :style="{'--tint':r.tint}"><img :src="r.photo" alt=""></div>
              <div class="summary"><div><strong>{{r.actor}}</strong><span class="eventtag" :style="{color:r.tag[2]}"><i class="material-icons">{{r.tag[1]}}</i>{{r.tag[0]}}</span></div>
                <p>{{desc(r.event)}}</p>
              </div>
              <i class="material-icons arrow">chevron_right</i>
            </button>
          </div>
          <div class="meter">
            <div><span><i class="material-icons">memory</i>模拟额度</span><strong>{{state.ledger.spent}} <small>/ {{cfg.budget}}</small></strong></div>
            <div class="track"><b :style="{width:100*state.ledger.spent/cfg.budget+'%'}"></b></div>
            <div class="stats">全程 {{state.ledger.requests}} 次请求<span v-if="state.ledger.pending">{{state.ledger.pending}} 笔待核对</span><span v-else>无真实费用</span></div>
          </div>
        </template>
        <template v-else>
          <button class="back" @click="selected=null; $el.scrollTo(0,0)"><i class="material-icons">arrow_back</i>全部成员</button>
          <div class="detail" :key="member.actor+'-'+state.round">
            <div class="identity">
              <div class="avatar" :style="{'--tint':member.tint}"><img :src="member.photo" alt=""></div>
              <div><h2>{{member.actor}} <small>第 {{pad(state.round)}} 轮</small></h2><span :style="{color:member.tag[2]}">{{member.tag[0]}}</span></div>
            </div>
            <h3>本轮行动 <code>{{member.event.action?.kind}}</code></h3>
            <p>{{desc(member.event)}}</p>
            <div v-if="member.event.receipt" class="receipt">
              <h3>执行回执</h3>
              <template v-if="member.event.result?.total!=null">
                <div>可变运费 <b>{{member.event.result.variable}}</b></div>
                <div>{{member.event.result.routes}} 条线路启用费 <b>{{member.event.result.fixed}}</b></div>
                <div>总成本 <b class="accent">{{member.event.result.total}}</b></div>
              </template>
              <p v-else>{{member.event.error || (member.event.status!=='ok'?member.tag[0]:member.event.result?.version?'已写入版本 '+member.event.result.version:member.event.result?'逆序对 '+member.event.result.inversions:'已记录')}}</p>
              <button v-if="member.event.action?.kind==='TEST' && member.event.status==='ok'" class="accent" @click="usePlan(member.event.action.plan,member.event.result)">在验算页查看方案 ↗</button>
            </div>
            <template v-if="member.event.view">
              <details open><summary>实际输入</summary>
                <p>可见消息 {{member.event.view.posts.length}} · 可见档案 {{member.event.view.files.length}}</p>
                <div class="post" v-for="msg in member.event.view.posts">{{msg.actor}} · 第 {{msg.round}} 轮<p>{{msg.text}}</p></div>
                <div class="post" v-if="member.event.view.notes">私人笔记<p>{{member.event.view.notes}}</p></div>
                <details><summary>查看完整输入</summary><pre>{{pretty(member.event.view)}}</pre></details>
              </details>
              <details><summary>原始输出与回执</summary><pre>{{pretty({response:member.event.raw,receipt:member.event.receipt})}}</pre></details>
              <details><summary>请求溯源</summary><pre>{{pretty({run:state.id,revision:state.round,actor:member.actor,request:member.event.request,ms:member.event.elapsed_ms,units:member.event.units})}}</pre></details>
            </template>
            <p v-else>没有发出决策请求。</p>
          </div>
        </template>
      </aside>
    </div>

    <div class="shade" v-if="modal" @click.self="modal=''">
      <section class="dialog" role="dialog" aria-modal="true">
        <button class="close" title="关闭" @click="modal=''"><i class="material-icons">close</i></button>
        <form v-if="modal==='new'" @submit.prevent="create">
          <h2>新建实验</h2><p>离线脚本 · 无预设角色 · 运行后配置冻结</p>
          <label>实验名称<input v-model="draft.title" required maxlength="32"></label>
          <label>实验场景<select v-model="draft.case">
            <option value="T1">三仓配送 · T1 基础运价</option><option value="T2">三仓配送 · T2 两条线路变价</option>
            <option value="T3">三仓配送 · T3 单条线路变价</option><option value="SEQ">序列校准 · 无配送规则</option>
          </select></label>
          <div class="formrow">
            <label>成员数<input v-model.number="draft.members" type="number" min="1" max="6" required></label>
            <label>轮次上限<input v-model.number="draft.limit" type="number" min="1" max="100" required></label>
            <label>模拟额度<input v-model.number="draft.budget" type="number" min="1" max="600" required></label>
          </div>
          <div class="formrow">
            <label>交流范围<select v-model="draft.isolation"><option :value="false">开放交流</option><option :value="true">成员隔离</option></select></label>
            <label>记忆<select v-model="draft.memory"><option value="long">长期保留</option><option value="short">最近两轮</option></select></label>
            <label>行动机会<select v-model="draft.schedule"><option v-for="(text,key) in strategies" :value="key">{{text}}</option></select></label>
          </div>
          <p>每次请求使用 1 份模拟额度，额度耗尽后跳过请求。</p>
          <div class="dialogfoot"><button type="button" class="btn subtle" @click="modal=''">取消</button><button class="btn primary" :disabled="loading || !draft.title.trim()">创建实验</button></div>
        </form>
        <template v-if="modal==='library'">
          <h2>切换实验</h2><p>切换视图不会暂停正在运行的实验。</p>
          <button v-for="run in runs" class="runitem" :title="run.id" :class="{accent:run.id===state.id}" @click="openRun(run.id)"><strong>{{run.title}}</strong><span>{{run.id.slice(0,5)}} · {{phases[run.phase]}} · {{run.turn}} 轮</span></button>
        </template>
        <template v-if="modal==='info'">
          <h2>实验配置</h2><p>{{cfg.title}} · {{cfg.case}} {{state.task.name}}</p>
          <div class="configline" v-for="(v,k) in {'成员数量':cfg.members,'轮次上限':cfg.limit,'交流范围':cfg.isolation?'成员隔离':'开放交流','调度策略':strategies[cfg.schedule],'私人记忆与档案':cfg.memory==='short'?'最近两轮':'长期保留','消息窗口':'最近两轮','可用动作':'POST · NOTE · SAVE · TEST · WAIT','当前快照 Mesa 步数':state.steps,'图内步骤':state.graph_steps,'网关请求总数':state.ledger.requests,'决策来源':'本地模拟脚本'}"><span>{{k}}</span>{{v}}</div>
          <p>脚本用于验证实验流程，行为不能作为自主决策的研究证据。</p>
        </template>
        <template v-if="modal==='stop'||modal==='resolve'">
          <h2>{{modal==='stop'?'结束本次实验？':'核对未结算请求'}}</h2>
          <p>{{modal==='stop'?'已提交数据将保留，可继续回放和导出。结束后无法再推进。':'本机共有 '+state.ledger.pending+' 笔未知请求。确认后每笔扣 1 份模拟额度，标记为结果缺失，恢复时不再派发。'}}</p>
          <div class="dialogfoot"><button class="btn subtle" @click="modal=''">取消</button><button class="btn primary" @click="command(modal)">{{modal==='stop'?'确认结束':'确认核对'}}</button></div>
        </template>
      </section>
    </div>
  </template>
  <div v-else class="boot">正在读取本机实验…</div>
</div>
`,
};
