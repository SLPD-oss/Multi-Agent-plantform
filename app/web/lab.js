import { OfficePanel } from '/assets/office-panel.js';
import { Floor, conference as seatsMeeting, desk, hrChairs, hrSeat } from '/assets/floor.js';
import { restFurniture } from '/assets/lounge.js';
import { MeetingActor } from '/assets/meeting-actor.js';
import { ClientPortrait, hairStyles, palettes, meetingPose } from '/assets/conference.js';
// 办公室是已提交事件的投影。位置、外观和浏览速度都不会影响调度与决策。
const seats = [
  ['employee-1', 'right', '#ffcb79'],
  ['dev-1', 'left', '#81d9ff'],
  ['employee-2', 'left', '#ecabdd'],
  ['dev-2', 'right', '#b9aeff'],
  ['Frontend-dev-1', 'left', '#8be3ca'],
  ['employee-3', 'left', '#ffab8c'],
];
// 选择两条公开留言的作者。新版优先使用回复关系，旧版只展示共同参与者，不补写回复。
function participants(board, cycle) {
  const posts = board.filter((p) => p.actor !== '研究者').reverse();
  const pairs = posts.filter(
    (p) =>
      p.reply && p.reply !== '研究者' && posts.some((q) => q.actor === p.reply && q.round < p.round),
  );
  if (pairs.length) {
    const p = pairs[cycle % Math.min(4, pairs.length)];
    return [posts.find((q) => q.actor === p.reply && q.round < p.round), p].filter(Boolean);
  }
  return posts.filter((p, i) => posts.findIndex((q) => q.actor === p.actor) === i).slice(0, 2);
}
function character(row, pose, frame) {
  const base = '/assets/office/' + row.sprite;
  let src = pose.rear ? base + '-rear-left.png' : row.photo;
  if (pose.walking)
    src =
      base + (pose.rear ? '-rear' : '-front') + '-left-walk' + ((pose.step ?? frame % 4) + 1) + '.webp';
  // 同一组素材中各成员的原始朝向有差异，按源图方向镜像。
  const i = Number(row.actor.slice(1)) - 1;
  const sourceRight = pose.walking
    ? pose.rear
      ? i !== 0
      : ![3, 5].includes(i)
    : pose.rear || row.face === 'left';
  return { ...row, ...pose, src, flip: sourceRight !== pose.right };
}
const decor = [
  ['snake-plant', 43, 38, 5.2],
  ['printer', 85, 57, 7.3],
  ['monstera-plant', 91, 65.2, 6.7],
  ['monstera-plant', 32, 74.2, 5.7],
  ['snake-plant', 73.2, 72.7, 4.8],
];
const actions = {
  off_duty: ['下班未派发', 'bedtime', '#abb5c9'],
  archived: ['已离岗', 'inventory_2', '#abb5c9'],
  admin: ['行政事务', 'work_outline', '#efc781'],
  CHAT: ['闲聊', 'chat', '#83e6c7'],
  COMMENT: ['自由发言', 'forum', '#83e6c7'],
  resting: ['休息中', 'free_breakfast', '#9eabbb'],
  blocked: ['无可用动作', 'lock', '#ecb589'],
  SPEAK: ['会议提案', 'forum', '#83e6c7'],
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
  remote_error: ['请求失败', 'cloud_off', '#ffa481'],
  unsent: ['未派发', 'block', '#abb5c9'],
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
          headers: { 'X-Agent-Lab': 'local', 'Content-Type': 'application/json' },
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
  components: { ClientPortrait, MeetingActor, OfficePanel },
  data() {
    return {
      state: null,
      figures: [],
      motionClock: { frame: 0 },
      hairStyles,
      palettes,
      appearance: { style: 0, hair: 0, skin: 1, shirt: 0, glasses: true },
      lookDraft: null,
      savingLook: false,
      line: null,
      room: 'office',
      department: 'journal',
      panelActor: '',
      extra: null,
      showControls: false,
      hrSeat,
      handoverSeat: hrChairs[0],
      hrBack: restFurniture('hrBack', hrChairs.slice(1)),
      hrDesk: restFurniture('hrDesk'),
      adminArt: { hr: restFurniture('hr', hrChairs.slice(1)), client: restFurniture('client') },
      cameras: ['office', 'meeting', 'lounge', 'transit', 'outside', 'hr', 'client'],
      roomNames: ['办公室', '会议室', '休息间', '途中', '公司外', '人事室', '联络室', '人事室'],
      counts: [0, 0, 0, 0],
      doors: [0, 0, 0],
      travel: false,
      seatsMeeting,
      roomArt: restFurniture(),
      profiles: [],
      personIndex: 0,
      custom: false,
      boardFilter: 'all',
      actions,
      permissions: ['POST', 'NOTE', 'SAVE', 'TEST', 'WAIT', 'COMMENT', 'SPEAK', 'CHAT'],
      motion: !matchMedia('(prefers-reduced-motion: reduce)').matches,
      agenda: '',
      message: '',
      proposal: null,
      runs: [],
      tab: 0,
      selected: null,
      modal: '',
      paidOp: '',
      lastBill: 0,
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
    operator() {
      return this;
    },
    staff() {
      return this.state.office;
    },
    off() {
      return this.staff.off;
    },
    onDuty() {
      return this.rows.filter((r) => this.isWorker(r.actor));
    },
    monitors() {
      // 大图和两个缩略图只是同一现场的三个窗口。行政房间可由研究台单独调取。
      const keys =
        this.room === 'hr' || this.room === 'client'
          ? [this.room, 'office', this.room === 'client' ? 'hr' : 'client']
          : ['office', 'meeting', 'lounge'];
      return Object.fromEntries(keys.map((k) => [k, this.cameras.indexOf(k)]));
    },
    adminRoom() {
      return ['hr', 'client'].includes(this.room);
    },

    currentChats() {
      return this.social.board.filter(
        (p) =>
          p.channel === 'chat' && p.round === this.state.round && this.social.resting[p.actor] < p.round,
      );
    },
    filteredBoard() {
      return this.social.board
        .filter((p) => this.boardFilter === 'all' || (p.channel || 'work') === this.boardFilter)
        .reverse();
    },
    social() {
      return this.state.collaboration;
    },
    meeting() {
      return this.social.meetings.at(-1);
    },
    opened() {
      return !!this.meeting && !this.meeting.outcome;
    },
    briefing() {
      return !this.off && !this.travel && this.opened && this.state.round === this.meeting.round;
    },
    conference() {
      return this.room === 'meeting';
    },
    closedMeetings() {
      return this.social.meetings.filter((m) => m.outcome).reverse();
    },
    orderedSpeeches() {
      return this.opened ? this.meeting.speeches.slice().sort((a, b) => b.round - a.round) : [];
    },
    latestSpeeches() {
      return this.orderedSpeeches.filter((s) => s.round === this.state.round);
    },
    pending() {
      return this.social.assignments.filter((t) => t.round === this.state.round);
    },
    personal() {
      return this.social.assignments.filter((t) => t.target === this.selected).reverse();
    },
    noWorkTools() {
      const blocked = this.cfg.profiles?.[this.selected]?.blocked || [];
      return ['POST', 'NOTE', 'SAVE', 'TEST', 'WAIT'].every((k) => blocked.includes(k));
    },
    canAssign() {
      return (
        this.canRun &&
        !this.opened &&
        this.selected &&
        this.isWorker(this.selected) &&
        !this.noWorkTools &&
        this.remaining > this.onDuty.findIndex((r) => r.actor === this.selected) &&
        !this.pending.some((t) => t.target === this.selected)
      );
    },
    canFinish() {
      return (
        !this.loading && !this.history && this.opened && (this.canRun || this.state.phase === 'done')
      );
    },
    metric() {
      return this.isDelivery ? '总成本' : '逆序对';
    },
    remaining() {
      return this.cfg.budget - this.state.ledger.requests;
    },
    lockReason() {
      if (this.off) return '已下班，请先上班。';
      if (this.history) return '历史回放中，返回最新后可操作。';
      if (this.state.phase === 'done') return '实验已结束。';
      if (!this.remaining) return this.cfg.live ? '请求次数已用完。' : '模拟额度已用完。';
      if (!this.canRun) return '请先暂停实验。';
      return '';
    },
    cfg() {
      return this.state.config;
    },
    rows() {
      return seats.slice(0, this.cfg.members).map(([sprite, face, tint], i) => {
        const [x, y] = desk[i];
        let actor = 'A' + pad(i + 1);
        let event = this.state.events[i] || { actor, status: 'ready' };
        return {
          actor,
          sprite,
          x,
          y,
          face,
          tint,
          event,
          tag: this.off
            ? ['已下班', 'bedtime', '#919fbc']
            : !this.isWorker(actor)
              ? this.staff.people[actor].stage === 'archived'
                ? actions.archived
                : actions.admin
              : label(event),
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
      return (
        !this.off && !this.loading && !this.history && ['ready', 'paused'].includes(this.state.phase)
      );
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
        else if (this.showControls) this.showControls = false;
        else this.selected = null;
      }
    };
    window.addEventListener('keydown', this.keys);
    try {
      // 头像设置独立读取。即使设置文件故障，仍允许打开实验。
      try {
        this.appearance = await request('/api/appearance');
      } catch (e) {
        this.warn(e);
      }
      this.runs = await request('/api/runs');
      const last = localStorage.getItem('agent-lab-last');
      await this.openRun(this.runs.find((r) => r.id === last)?.id || this.runs[0].id);
      // 预热本地帧，首次起步时不等待磁盘加载。
      for (const [sprite] of seats)
        for (const dir of ['front', 'rear'])
          for (let f = 1; f <= 4; f++) {
            new Image().src = '/assets/office/' + sprite + '-' + dir + '-left-walk' + f + '.webp';
          }
      // 步行按经过的时间插值，会议道具仍按每秒十帧绘制。
      this.lastAnimation = performance.now();
      this.motionTimer = setInterval(() => this.animate(), 40);
      // 轮询只检查版本变化。刷新或多开页面都不会生成动作。
      this.timer = setInterval(() => this.poll(), 650);
    } catch (e) {
      this.warn(e);
    }
  },
  beforeUnmount() {
    clearInterval(this.timer);
    clearInterval(this.motionTimer);
    clearTimeout(this.notice);
    window.removeEventListener('keydown', this.keys);
  },
  methods: {
    request,
    isWorker(a) {
      const s = this.staff;
      return s.people[a]?.stage === 'active' && s.hr !== a && !s.visiting.includes(a);
    },
    name(a) {
      const p = this.staff.people[a];
      return p?.alias || p?.name || a;
    },
    showOffice(section = 'journal', actor = '') {
      this.department = section;
      this.panelActor = actor || this.selected || 'A01';
      this.modal = 'office';
    },
    async saveOffice(op, payload) {
      if (this.history || this.loading) throw Error('请返回最新状态后操作');
      const { id, version } = this.state;
      this.loading = true;
      try {
        await request(urlFor(id) + '/office', { ...payload, op, version, key: crypto.randomUUID() });
        await this.read(id);
      } finally {
        this.loading = false;
      }
    },
    viewOffice(room) {
      this.modal = '';
      this.tab = 0;
      this.switchRoom(room);
    },
    inspectEvent(n) {
      this.modal = '';
      this.tab = 1;
      this.seek(n.round, n.actor);
    },
    editLook() {
      this.lookDraft = copy(this.appearance);
      this.modal = 'look';
    },
    shuffleLook() {
      // 使用独立的浏览器随机源换装，不触碰世界的种子或成员配置。
      const pick = (count) => Math.floor(Math.random() * count);
      for (const p of this.palettes) this.lookDraft[p.key] = pick(p.colors.length);
      this.lookDraft.style = pick(this.hairStyles.length);
      this.lookDraft.glasses = !!pick(2);
    },
    async saveLook() {
      if (this.savingLook) return;
      this.savingLook = true;
      try {
        this.appearance = await request('/api/appearance', this.lookDraft);
        if (this.modal === 'look') this.modal = '';
      } catch (e) {
        this.warn(e);
      } finally {
        this.savingLook = false;
      }
    },
    // 仅在已提交指令改变时更新目的地。切实验、跳读历史和首次加载使用快照中的最终位置。
    syncFloor(snap) {
      const targets = this.rows.map((r) =>
        this.off || this.staff.people[r.actor].stage === 'archived'
          ? 4
          : this.staff.hr === r.actor
            ? 5
            : this.staff.people[r.actor].stage !== 'active'
              ? 7
              : this.staff.visiting.includes(r.actor)
                ? 6
                : this.opened
                  ? 1
                  : Object.hasOwn(this.social.resting || {}, r.actor)
                    ? 2
                    : 0,
      );
      // 另聘行政人员独享一条路线，不出现在六个任务席位或会议投票中。
      const extra = [!this.off && this.staff.hr === 'HR' ? 5 : 4];
      if (snap || !this.motion) this.hrFloor = new Floor(extra);
      else this.hrFloor.dispatch(extra);
      if (snap || (!this.motion && this.floor.members.some((p) => p.target !== targets[p.i]))) {
        this.floor = new Floor(targets);
        this.cycle = 0;
      } else this.floor.dispatch(targets);
      const key = [this.state.id, this.state.round, this.opened ? this.meeting.id : ''].join('/');
      if (snap || this.sceneKey !== key) {
        this.motionClock.frame = 0;
        this.sceneKey = key;
      }
      this.paintFloor();
    },
    nextSpeaker() {
      this.motionClock.frame = (Math.floor(this.motionClock.frame / 50) + 1) * 50;
      this.paintFloor(true);
    },
    // 三个窗口使用相同的时钟。仅用实际留言触发串门，回放从不调用决策接口。
    animate() {
      const now = performance.now();
      const dt = Math.min(0.16, (now - this.lastAnimation) / 1000);
      this.lastAnimation = now;
      if (!this.floor || !this.motion || document.hidden) return;
      const floor = this.floor;
      floor.advance(dt);
      this.hrFloor.advance(dt);
      if (floor.ready !== null) {
        const tick = Math.floor((floor.now - floor.ready) * 10);
        if (tick !== this.lastTick) this.motionClock.frame++;
        else if (!this.travel && !floor.visit && !this.counts[2]) return;
        this.lastTick = tick;
        if (
          !floor.visit &&
          !this.off &&
          !this.opened &&
          floor.now - floor.ready > 1.3 &&
          floor.now >= floor.nextVisit
        ) {
          const posts = this.social.board.filter(
            (p) => !p.channel && floor.members[Number(p.actor.slice(1)) - 1]?.room === 0,
          );
          floor.nextVisit = floor.now + 1.5;
          const pair = participants(posts, this.cycle);
          if (pair.length === 2) {
            const [host, guest] = pair.map((p) => Number(p.actor.slice(1)) - 1);
            floor.converse(guest, host, pair);
            this.cycle++;
          }
        }
      }
      this.paintFloor();
    },
    // 只渲染单份位置。过门者暂计入途中，入座后再绘制手臂、笔记本和电脑。
    paintFloor(jump = false) {
      const floor = this.floor,
        frame = this.motionClock.frame,
        v = floor.visit;
      this.counts = floor.counts();
      const hr = this.hrFloor.pose(this.hrFloor.members[0]);
      this.extra =
        hr.room === 5
          ? character(
              {
                actor: 'A03',
                sprite: 'employee-2',
                face: 'left',
                photo: '/assets/office/employee-2-front-left.png',
              },
              hr,
              frame,
            )
          : null;
      this.counts[5] += this.counts[7] + (this.extra ? 1 : 0);
      if (hr.room === 3) this.counts[3]++;
      this.travel = floor.ready === null || this.hrFloor.ready === null;
      this.doors = this.cameras.map((_, i) =>
        i === 5 ? Math.max(floor.door(i), floor.door(7), this.hrFloor.door(i)) : floor.door(i),
      );
      const list = this.latestSpeeches;
      const start = this.opened ? Math.max(0, this.state.round - this.meeting.round - 1) : 0;
      const speech =
        !this.travel && list.length ? list[(start + Math.floor(frame / 50)) % list.length] : null;
      const speaker = speech ? this.rows.findIndex((r) => r.actor === speech.actor) : -1;
      const guest =
        v && floor.now >= v.arrived && floor.now < v.leave
          ? v.lines[floor.now - v.arrived < 2.3 ? 0 : 1]
          : null;
      const chats = this.currentChats;
      const chat = !this.travel && chats.length ? chats[Math.floor(frame / 25) % chats.length] : null;
      const lines = this.off ? [] : [guest, this.opened ? speech : null, chat];
      this.line = lines[this.cameras.indexOf(this.room)];
      this.figures = this.rows.map((r, i) => {
        const pose = floor.pose(floor.members[i]);
        if (pose.room === 7) pose.room = 5;
        if (pose.meetingSeat) {
          Object.assign(pose, meetingPose(i, speaker, this.briefing, frame));
          const last = this.figures[i];
          if (!jump && frame && last?.meetingSeat) {
            const change = last.activity !== pose.activity;
            pose.previous = change ? last.activity : last.previous;
            pose.changedAt = change ? frame : last.changedAt;
          }
        } else pose.talk = lines[pose.room]?.actor === r.actor;
        return character(r, pose, frame);
      });
    },
    byId(actor) {
      return this.rows.find((r) => r.actor === actor);
    },
    switchRoom(room) {
      this.room = room;
      this.selected = null;
      this.zoom = 1;
      this.paintFloor();
      this.$refs.panel?.scrollTo(0, 0);
    },
    compose(modal, proposal = null) {
      this.boardFilter = 'all';
      this.proposal = proposal;
      this.message = proposal ? '采用 ' + proposal.actor + ' 的第 ' + proposal.round + ' 轮方案。' : '';
      this.modal = modal;
      this.$nextTick(() => this.$refs.message?.focus({ preventScroll: true }));
    },
    // 弹窗中的草稿不进入成员视图。提交成功后重新读库，失败时允许研究者修正重试。
    async issue(op) {
      if (this.loading || this.history) return;
      this.loading = true;
      const { id, version } = this.state;
      const body = {
        op,
        version,
        key: crypto.randomUUID(),
        text:
          { work: '返回工位', break: '两人小休', rest: '全员休息' }[op] ||
          (op === 'meet' ? this.agenda : this.message).trim(),
      };
      if (op === 'assign') body.target = this.selected;
      if (op === 'decide') body.proposal = this.proposal.seq;
      if (op === 'close' && !body.text) body.text = '本次未采纳方案。';
      try {
        await request(urlFor(id) + '/directions', body);
        await this.read(id);
        if (op === 'meet') this.agenda = '';
        if (op !== 'board') this.modal = '';
        this.message = '';
        this.$nextTick(() => {
          this.$refs.board?.scrollTo(0, 0);
          this.$refs.panel?.scrollTo(0, 0);
        });
      } catch (e) {
        this.warn(e);
      } finally {
        this.loading = false;
      }
    },
    showPlan(s) {
      this.planSource = '会议提案 · ' + s.actor + ' · 第 ' + s.round + ' 轮';
      this.plan = copy(s.plan);
      this.tab = 2;
      this.check();
    },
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
        // 联网单步可能耗时较长。刷新本地在途记录，不查询外部余额。
        const progress =
          current.config.live &&
          ['stepping', 'running', 'pausing'].includes(head.phase) &&
          Date.now() - this.lastBill > 1900;
        if (progress) this.lastBill = Date.now();
        if (this.state === current && !this.loading && (head.version !== current.version || progress))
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
      const wasHistory = this.history;
      this.state = data;
      this.history = round !== null && round !== data.turn;
      if (reset) {
        this.selected = null;
        this.room = 'office';
        this.showControls = false;
        this.agenda = '';
        this.proposal = null;
        this.message = '';
        this.tab = 0;
        this.resetPlan();
      }
      this.syncFloor(reset || wasHistory || this.history);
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
    // 对照条件只能随新实验提交。复制现有配置，始终保留源实验及已采集的数据。
    customize() {
      const i = Number(this.selected.slice(1)) - 1;
      this.newRun();
      this.custom = true;
      this.personIndex = i;
      Object.assign(this.draft, copy(this.cfg), { title: '对照 · ' + this.cfg.title.slice(0, 26) });
      for (const [actor, profile] of Object.entries(this.cfg.profiles || {}))
        this.profiles[Number(actor.slice(1)) - 1] = copy(profile);
    },
    newRun() {
      this.custom = false;
      this.personIndex = 0;
      this.profiles = seats.map(() => ({ job: '', trait: '', memo: '', share: false, blocked: [] }));

      this.draft = {
        title: '配送实验 ' + pad(this.runs.length + 1),
        members: 6,
        budget: 120,
        limit: 20,
        case: 'T1',
        memory: 'long',
        schedule: 'fixed',
        isolation: false,
        allow_chat: false,
        chat_rounds: 2,
      };
      this.modal = 'new';
    },
    async create() {
      if (this.loading || !this.draft.title.trim()) return;
      this.loading = true;
      try {
        const cfg = copy(this.draft);
        if (cfg.live) {
          const live = cfg.live;
          if (['hit', 'miss', 'output', 'cap'].some((k) => !Number(live[k])))
            throw Error('费率和本地预算请填写正数');
          const today = new Date();
          if (
            live.price_date >
            [today.getFullYear(), pad(today.getMonth() + 1), pad(today.getDate())].join('-')
          )
            throw Error('价格日期不能晚于今天');
        }
        cfg.profiles = {};
        if (cfg.isolation || cfg.members < 2) cfg.allow_chat = false;
        if (!cfg.allow_chat) cfg.chat_rounds = 2;
        this.profiles.slice(0, cfg.members).forEach((p, i) => {
          if (p.job.trim() || p.trait.trim() || p.memo.trim() || p.blocked.length)
            cfg.profiles['A' + pad(i + 1)] = {
              ...p,
              share: !!p.job.trim() && p.share && !cfg.isolation && cfg.members > 1,
            };
        });
        const created = await request('/api/runs', cfg);
        this.runs = await request('/api/runs');
        await this.openRun(created.id);
      } catch (e) {
        this.warn(e);
      } finally {
        this.loading = false;
      }
    },
    async command(op, paid = false) {
      if (this.loading || this.history) return;
      // 每次手动推进或开启连续运行都单独确认。上班和打开窗口不触发决策请求。
      if (this.cfg.live && !paid && ['start', 'step'].includes(op)) {
        this.paidOp = op;
        this.modal = 'paid';
        return;
      }
      this.modal = '';
      this.loading = true;
      const id = this.state.id;
      if (op === 'clockout' || op === 'clockin') {
        this.motion = true;
        this.showControls = false;
      }
      try {
        // 连续运行在后台提交，控制命令发出前读取最新版本，避免用上次轮询的旧轮次。
        const key = crypto.randomUUID();
        const send = (version) =>
          request(urlFor(id) + '/commands', { op, paid, version, key, interval: 1.8 / this.rate });
        try {
          await send(this.active ? (await request(urlFor(id) + '/head')).version : this.state.version);
        } catch (e) {
          // 头信息返回后可能恰好提交一轮。仅为同一班次的下班请求重试一次，避免误停新班次。
          if (op !== 'clockout' || !e.message.includes('世界版本已更新')) throw e;
          const fresh = await request(urlFor(id));
          if (fresh.office.shift !== this.staff.shift) throw e;
          if (!fresh.office.off) await send(fresh.version);
        }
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
          resting: '本轮休息，未发起请求',
          blocked: '当前权限没有可用动作',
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
<div class="lab" :class="{still:!motion || modal}">
  <div class="notice" role="alert" v-if="problem">{{problem}}</div>
  <template v-if="state">
    <header class="topbar">
      <div class="brandline">
        <div class="brand"><img src="/assets/mark.svg" alt="">Agent Lab</div>
        <button class="switcher" @click="library" title="切换实验"><span>{{cfg.title}}</span><i class="material-icons">expand_more</i></button>
      </div>
      <nav><button v-for="(t,i) in tabs" :class="{current:tab===i}" @click="tab=i"><i class="material-icons">{{t[0]}}</i>{{t[1]}}</button></nav>
      <div class="endtools">
        <button class="btn subtle research-open" aria-label="研究台" title="研究台" @click="showOffice()"><i class="material-icons">layers</i><span>研究台</span></button>
        <a class="btn subtle" :href="urlFor(state.id)+'/export'" download title="导出脱敏 ZIP"><i class="material-icons">file_download</i><span>导出</span></a>
        <button class="btn primary" @click="newRun"><i class="material-icons">add</i>新建实验</button>
      </div>
    </header>
    <div class="workspace">
      <main>
        <section v-if="tab===0" class="office" :class="{night}">
          <div class="scenehead">
            <div class="phase" :class="{live:active || history}"><b></b>{{history?'历史回放':off?'已下班':phases[state.phase]}}<em></em>第 {{pad(state.round)}} 轮</div>
            <div class="subline">{{travel?(motion?'移动中':'点小人图标继续移动')+' · 途中 '+counts[3]+' 人':cfg.case+' · '+state.task.name}}</div>
          </div>
          <div class="viewtools floating">
            <button :class="{accent:motion}" :title="motion?'暂停人物动画':'开启动画'" @click="motion=!motion"><i class="material-icons">{{motion?'directions_walk':'accessibility'}}</i></button>
            <button :class="{accent:tags}"  title="切换成员标签" aria-label="成员标签" @click="tags=!tags"><i class="material-icons">badge</i></button>
            <button :title="night?'日间场景':'夜间场景'" @click="night=!night"><i class="material-icons">{{night?'light_mode':'dark_mode'}}</i></button>
          </div>
          <div class="camera-grid">
          <section v-for="(c,key) in monitors" :key="key" :class="['camera', {large:key===room, small:key!==room,conferenceScene:c===1,night}]" :data-camera="key">
          <div class="camtag"><b></b>{{roomNames[c]}} · {{counts[c]}} 人</div>
          <div class="stage" :inert="key!==room" :style="{transform:'translate(-50%,-50%) scale('+(key===room?zoom:1)+')'}">
            <template v-if="c!==1">
              <img :class="key===room?'room':'mini-bg'" :src="'/assets/office/office-'+(night?'night':'day')+'.png'" alt="Claude Office 像素办公室" draggable="false">
              <!-- 家具只使用本机固定绘图，不插入留言或其他用户文本。 -->
              <div v-if="c===2" class="furniture" v-html="roomArt"></div>
              <template v-else-if="c>=5">
                <div class="furniture" v-html="adminArt[key]"></div>
                <!-- 人事桌面挡住后排人物的下半身。交接椅有人时仅显示人物自带的椅背。 -->
                <template v-if="c===5">
                  <img class="obj chair hr-chair" :style="{...point(...hrSeat,5.3),zIndex:510}" src="/assets/office/meeting-chair-front-right.webp" alt="">
                  <div class="furniture hr-desk" v-html="hrDesk"></div>
                  <div class="furniture hr-back" v-html="hrBack"></div>
                  <img v-if="!figures.some(r=>r.hrSlot===0)" class="obj chair guest-chair" :style="point(...handoverSeat,4.7)" src="/assets/office/meeting-chair-rear-left.webp" alt="">
                </template>
                <img class="obj" :style="point(19,54,7)" src="/assets/office/monstera-plant.png" alt="">
                <img class="obj" :style="c===5?point(85,65,6):point(76,69,6)" src="/assets/office/snake-plant.png" alt="">
                <button v-if="key===room" class="wall" @click="showOffice(c===5?'hand':'reception')"><span>{{c===5?'交接看板':'接待预约'}}</span></button>
                <button v-if="c===6&&staff.hours&&!off" class="client-avatar" title="甲方联络" @click="showOffice('reception')"><client-portrait :look="appearance" :talking="!!staff.visiting.length"/></button>
                <button v-if="c===5&&extra" class="obj person external-hr hr-staff" :class="{seated:extra.sitting,walking:extra.walking}" title="行政 HR" :style="{...point(extra.x,extra.y,6),opacity:extra.visible}" @click="showOffice('hr')"><img class="body-art" :src="extra.src" :style="{scale:extra.flip?'-1 1':'1 1'}"><span class="nametag">HR</span></button>
              </template>
              <template v-else>
              <img class="obj" v-for="[name,x,y,w] in decor" :src="'/assets/office/'+name+'.png'" :style="point(x,y,w)" alt="">
              <button v-if="key===room" class="wall" aria-label="公共留言板" @click="compose('board')">
                <span><i class="material-icons">sticky_note_2</i>留言板 <b>{{social.board.length}}</b></span>
              </button>
              <button v-if="key===room" class="rules-wall" title="公司纪律表" aria-label="公司纪律表" @click="showOffice('rules')"><span>纪律表</span><b></b><b></b><b></b></button>
              <img v-for="r in rows" class="obj desk" :style="point(r.x+(r.face==='right'?5.5:-5.5),r.y-1,10.3)" :src="'/assets/office/standing-desk-'+(r.face==='right'?'right':'left')+'-front.png'" alt="">
             </template>
            </template>
            <template v-else>
              <img :class="key===room?'room':'mini-bg'" :src="'/assets/office/meeting-room-'+(night?'night':'day')+'.webp'" alt="会议室" draggable="false">
              <button v-if="key===room || opened" class="tv" :class="{onair:briefing}" title="设置我的像素形象" aria-label="设置我的像素形象" @click="editLook">
                <client-portrait :look="appearance" :talking="briefing"></client-portrait>
                <span>甲方</span><b v-if="briefing" class="audio-bars"><i></i><i></i><i></i><i></i></b>
              </button>
              <button v-if="key===room" class="tv-label" title="编辑外观" @click="editLook"><i class="material-icons">{{briefing?'campaign':'videocam'}}</i>{{briefing?'甲方 · 任务说明':'我的形象'}}<i v-if="!briefing" class="material-icons">edit</i></button>
              <img class="obj" :style="point(15.4,60.7,7.7)" src="/assets/office/monstera-plant.png" alt="">
              <img class="obj" :style="point(85.6,63.2,6.4)" src="/assets/office/snake-plant.png" alt="">
              <img class="obj table-art" :style="{...point(48.9,77,38),zIndex:380}" src="/assets/office/meeting-table.webp" alt="">
            </template>
            <div class="light" :style="{opacity:doors[c]}"></div>
            <div v-if="doors[c]>0" class="door"><div class="door-cover" :style="{transform:'scaleX('+(1-doors[c]*.97)+')'}"><span class="door-line">{{key.toUpperCase()}}</span></div></div>
            <template v-for="(r,i) in figures" :key="r.actor">
              <img v-if="c===0 && (r.room!==0||!r.sitting)" class="obj chair" :style="{...point(rows[i].x,rows[i].y,4.7),scale:rows[i].face==='right'?'-1 1':'1 1'}" src="/assets/office/meeting-chair-rear-left.webp" alt="">
              <img v-if="c===1&&(!(i%2)||!r.meetingSeat)" class="obj chair" :style="{...point(seatsMeeting[i][0]-.65,seatsMeeting[i][1]-.4,5.5),zIndex:i%2?590:350}" :src="'/assets/office/meeting-chair-'+(i%2?'rear-left':'front-right')+'.webp'" alt="">
              <button v-if="r.room===c" class="obj person" :data-side="r.meetingSeat?(r.near?'near':'far'):null" :data-activity="r.activity" :class="{'hr-staff':c===5&&!r.rear,'hr-waiting':r.bench,chosen:r.actor===selected,working:motion&&r.sitting,seated:r.sitting,walking:r.walking,speaking:r.talk}" :style="{...point(r.x,r.y,r.meetingSeat?7:6),opacity:r.visible,zIndex:r.depth||Math.round(r.y*10)+1,'--tint':r.tag[2],'--delay':(-i*0.4)+'s'}" :aria-label="'查看 '+r.actor" @click="inspect(r.actor)">
                <meeting-actor v-if="r.meetingSeat" :figure="r" :index="i" :clock="motionClock"></meeting-actor>
                <img v-else class="body-art" :style="{scale:r.flip?'-1 1':'1 1'}" :src="r.src" alt="" draggable="false">
                <img v-if="r.meetingSeat?r.near:r.rear&&r.sitting&&!r.bench" class="seat-back" :style="{scale:!r.meetingSeat&&r.right?'-1 1':'1 1'}" src="/assets/office/meeting-chair-rear-left.webp" alt="">
                <svg v-if="r.meetingSeat&&r.talk" class="voice" :class="{reverse:r.near}" viewBox="0 0 18 22" aria-hidden="true">
                  <path stroke="#17302b" stroke-width="5" d="M3 7L7 2 M6 12L16 10 M5 17L12 20"/>
                  <path stroke="#a8ffdc" stroke-width="3" d="M3 7L7 2 M6 12L16 10 M5 17L12 20"/>
                </svg>
                <span v-if="r.talk&&!r.meetingSeat" class="bubble" aria-hidden="true"><i></i><i></i><i></i></span>
                <span class="nametag" v-if="(tags || selected===r.actor || r.talk)&&(!r.talk||r.meetingSeat)"><i class="material-icons">{{r.talk?'chat':r.tag[1]}}</i>{{name(r.actor)}}<b v-if="r.talk">•••</b></span>
                <small>{{r.tag[0]}}</small>
              </button>
            </template>
          </div>
          <button v-if="key!==room" class="preview" :aria-label="'放大'+roomNames[c]" @click="switchRoom(key)"><i class="material-icons">open_in_full</i></button>
          </section></div>
          <div class="meeting-line" v-if="conference && (briefing || line)">
            <button v-if="briefing" class="caption-text" :title="meeting.text" @click="modal='agenda'">
              <strong>甲方 · 你</strong><span>{{meeting.text}}</span><i class="material-icons">open_in_full</i>
            </button>
            <template v-else>
              <button class="caption-text" :title="line.text" @click="inspect(line.actor)">
                <strong>{{name(line.actor)}} · 第 {{line.round}} 轮</strong><span>{{line.text}}</span>
              </button>
              <button v-if="latestSpeeches.length>1" class="next-speaker" title="下一位 · 仅回放" aria-label="下一位发言" @click="nextSpeaker"><i class="material-icons">skip_next</i></button>
            </template>
          </div>
          <button class="caption" v-else-if="line" :title="line.text" @click="compose('board')">
            <strong>{{name(line.actor)}} · 第 {{line.round}} 轮</strong><span>{{line.channel?'闲聊中':'工位交流'}} · 打开留言板</span><i class="material-icons">chevron_right</i>
          </button>
          <div class="rooms floating">
            <button :class="{accent:room==='office'}" @click="switchRoom('office')"><i class="material-icons">desktop_windows</i>办公室</button>
            <button :class="{accent:room==='lounge'}" @click="switchRoom('lounge')"><i class="material-icons">local_cafe</i>休息间</button>
            <button v-if="staff.hr||adminRoom" :class="{accent:room==='hr'}" @click="switchRoom('hr')">人事室</button>
            <button v-if="staff.hours||adminRoom" :class="{accent:room==='client'}" @click="switchRoom('client')">联络室</button>
            <button :class="{accent:conference}" @click="switchRoom('meeting')"><i class="material-icons">groups</i>会议室<b v-if="opened"></b></button>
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
          <p>初案和手工试算不计入成员成绩。已确认的会议方案另存于会议室。</p>
        </section>
        <div v-if="state.fault" class="fault">{{state.fault}} <button v-if="state.phase==='review'" @click="cfg.live?showOffice('models'):modal='resolve'">核对请求</button></div>
        <div class="playback" v-if="showControls||history">
          <span>回放</span>
          <div class="scrub" :title="'回放已提交的第 0 至 '+state.turn+' 轮'">
            <input type="range" aria-label="回放轮次" min="0" :max="state.turn || 1" :disabled="!state.turn||loading" :value="state.round" @input="seek(Number($event.target.value))" :style="{'--filled':100*state.round/(state.turn||1)+'%'}">
            <div class="ticks"><span v-for="i in Math.min(state.turn+1,21)"></span></div>
          </div>
          <span>{{state.round}} / {{state.turn}}</span><button v-if="!history" title="收起回放" @click="showControls=false">×</button>
        </div>
        <footer class="playbar shiftbar">
        <template v-if="!history">
          <div class="shift-stamp"><b>{{off?'已下班':'第 '+staff.shift+' 班'}}</b><small>{{off?'已停止新请求':onDuty.length+' 人在岗'}}{{state.ledger.pending?' · 待核对 '+state.ledger.pending:''}}</small></div>
          <button class="btn shift-action" :class="off?'primary':'checkout'" :disabled="loading||['done','stopping'].includes(state.phase)||off&&!['paused','ready'].includes(state.phase)" @click="command(off?'clockin':'clockout')"><i class="material-icons">{{off?'login':'logout'}}</i>{{off?'上班':'下班'}}</button>
          <div class="shift-tools">
          <button class="play" :disabled="(!canRun||travel)&&!active || loading" @click="command(active?'pause':'start')" :title="active?'暂停':'连续运行'" :aria-label="active?'暂停':'连续运行'"><i class="material-icons">{{active?'pause':'play_arrow'}}</i></button>
          <button class="transport" title="单步" aria-label="单步" :disabled="!canRun||travel" @click="command('step')"><i class="material-icons">skip_next</i></button>
          <button class="transport stop" title="结束实验" aria-label="结束实验" :disabled="!canRun&&!active&&!(off&&state.phase==='paused')" @click="modal='stop'"><i class="material-icons">stop</i></button>
          <select v-model.number="rate" title="连续运行速度" aria-label="连续运行速度" :disabled="active">
            <option v-for="v in [0.5,1,2,4]" :value="v">{{v}}×</option>
          </select>
          <button class="transport" :class="{accent:showControls}" aria-label="历史回放" title="历史回放" @click="showControls=!showControls"><i class="material-icons">history</i></button>
          </div>
        </template>
        <template v-else><strong>正在回放 · 第 {{state.round}} 轮</strong><button class="btn primary" @click="showControls=false;seek(null)"><i class="material-icons">last_page</i>返回最新</button></template>
        </footer>
      </main>

      <aside ref="panel">
        <div v-if="tab===0&&adminRoom&&!member" class="movement">
          <h2>{{room==='hr'?'人事办公室':'甲方联络室'}}</h2>
          <p>{{room==='hr'?(staff.hr?'值班 · '+staff.hr:'尚未任命 HR'):(staff.hours||'未开放来访')}}</p>
          <div class="line-actions"><button class="btn primary" @click="showOffice(room==='hr'?'hr':'reception')">{{room==='hr'?'招聘与审批':'接待预约'}}</button>
          <button v-if="room==='hr'" class="btn subtle" @click="showOffice('hand')">工作交接</button></div>
        </div>
        <div v-else-if="tab===0&&!member&&!conference" class="movement">
          <div class="movement-actions">
            <button class="btn subtle" :disabled="!canRun||opened||pending.length>0||onDuty.length<3" @click="issue('break')">两人小休</button>
            <button class="btn subtle" :disabled="!canRun||opened||pending.length>0" @click="issue('rest')">全员休息</button>
            <button class="btn subtle" :disabled="!canRun||opened||pending.length>0||!Object.keys(social.resting).length" @click="issue('work')">返岗</button>
          </div>
          <p>{{opened?'会议进行中，请到会议室结束讨论':pending.length?'先推进待投递的单独任务':cfg.allow_chat?'闲聊已开 · 每次休息最多 '+cfg.chat_rounds+' 轮':'休息期间关闭闲聊'}}<button class="accent" @click="compose('board')">留言板 ↗</button></p>
        </div>
        <section class="conference" v-if="conference && tab===0 && !member">
          <div class="asidehead"><h2>会议室 <small>{{counts[1]}} / {{onDuty.length}}</small></h2><span class="badge"><b></b>{{travel&&opened?'正在入场':briefing?'说明任务':opened?'讨论中':cfg.live?'DeepSeek':'离线模拟'}}</span></div>
          <div v-if="opened" class="attendees">
            <button v-for="r in figures.filter(r=>isWorker(r.actor))" :aria-label="'会议成员 '+r.actor" @click="inspect(r.actor)" :class="{speaking:r.talk}">
              <div class="avatar" :style="{'--tint':r.tint}"><img :src="r.photo" alt=""></div>{{r.actor}}
            </button>
          </div>
          <p v-if="!social.shared">单人或隔离实验未开放集体讨论。可以点选成员单独布置任务。</p>
          <template v-else>
            <h3>{{opened?'本次议题':'集体任务'}} <span>甲方 · 你</span></h3>
            <template v-if="!opened">
              <textarea aria-label="集体任务" v-model="agenda" :disabled="!canRun" maxlength="400" rows="3" :placeholder="isDelivery?'例如，比较不同方案的运费和线路数量':'例如，比较不同排列的逆序对数量'"></textarea>
              <p>{{pending.length?'有单独任务待投递，请先推进一轮。':lockReason||'召集后成员会从各房间走到这里。可逐轮收集意见，由你确认最终方案。'}}</p>
              <button class="btn primary full" aria-label="召集会议" :disabled="!canRun||!agenda.trim()||pending.length>0||onDuty.length<2||remaining<onDuty.length" @click="issue('meet')"><i class="material-icons">groups</i>召集会议</button>
            </template>
            <template v-else>
              <div class="topic">{{meeting.text}}</div>
              <p>{{lockReason||'成员可自由发言、提交方案或等待。'}}</p>
              <div class="deliberate">
                <button class="btn primary" :disabled="!canRun||travel||remaining<onDuty.length" @click="command('step')"><i class="material-icons">forum</i>{{meeting.speeches.length?'继续讨论':'征集意见'}}</button>
                <button class="btn subtle" :disabled="!canFinish" @click="compose('close')">结束讨论</button>
              </div>
            </template>
            <p class="allowance">每轮最多 {{onDuty.length}} {{cfg.live?'次请求':'份模拟额度'}} · 剩余 {{remaining}} 份{{remaining<onDuty.length?'，不足一轮':''}}</p>
            <div v-if="opened && meeting.speeches.length">
              <h3>成员意见 <span>{{metric}}越低越好</span></h3>
              <article v-for="s in orderedSpeeches" :key="s.seq" class="speech" :class="{floor:figures.find(f=>f.actor===s.actor)?.talk && s.round===state.round}">
                <div class="author"><strong>{{name(s.actor)}}</strong>第 {{pad(s.round)}} 轮 <b>{{s.plan?metric+' '+s.score:'自由发言'}}</b></div>
                <p>{{s.text}}</p>
                <div v-if="s.plan" class="options"><button @click="showPlan(s)">查看验算 ↗</button><button class="accent" @click="compose('decide',s)" :disabled="!canFinish">选用此案</button></div>
              </article>
            </div>
            <div v-for="m in closedMeetings" :key="m.id" class="minutes">
              <h3>{{m.outcome.choice?'已确认方案':'会议已结束'}} <span>第 {{pad(m.outcome.round)}} 轮</span></h3>
              <div class="topic">{{m.text}}</div>
              <p>{{m.outcome.text}}</p>
              <button class="accent" v-if="m.outcome.choice" @click="showPlan(m.outcome.choice)">{{m.outcome.choice.actor}} · {{metric}} {{m.outcome.choice.score}} · 查看方案 ↗</button>
              <details><summary>会议记录 · {{m.speeches.length}} 条发言</summary>
                <div v-for="s in m.speeches" class="post">
                  <span v-if="!s.plan">{{name(s.actor)}} · 第 {{s.round}} 轮 · 自由发言</span><button v-else @click="showPlan(s)">{{name(s.actor)}} · 第 {{s.round}} 轮 · {{metric}} {{s.score}} ↗</button><p>{{s.text}}</p>
                </div>
              </details>
            </div>
            <p class="disclaimer">本地脚本只处理当前题面。{{isDelivery?'议题可指定“运费”或“线路”作为比较重点。':''}}发布任务、留言或召集会议会标记研究者干预。</p>
          </template>
        </section>
        <template v-else-if="!member">
          <div class="asidehead"><h2>成员动态 <small>{{cfg.members}}</small></h2><button class="badge provider-link" aria-label="模型与用量" @click="showOffice('models')"><b></b>{{cfg.live?'DeepSeek':'离线模拟'}} ↗</button></div>
          <div class="members">
            <button class="rowbtn" v-for="(r,i) in rows" :key="r.actor" @click="inspect(r.actor)">
              <div class="avatar" :style="{'--tint':r.tint}"><img :src="r.photo" alt=""></div>
              <div class="summary"><div><strong :title="r.actor">{{name(r.actor)}}</strong><span class="eventtag" :style="{color:r.tag[2]}"><i class="material-icons">{{r.tag[1]}}</i>{{r.tag[0]}}</span></div>
                <p>{{roomNames[figures[i].room]}} · {{cfg.profiles?.[r.actor]?.job||desc(r.event)}}</p>
              </div>
              <i class="material-icons arrow">chevron_right</i>
            </button>
          </div>
          <div class="meter">
            <div><span><i class="material-icons">memory</i>{{cfg.live?'已结算请求':'模拟额度'}}</span><strong>{{state.ledger.spent}} <small>/ {{cfg.budget}}</small></strong></div>
            <div class="track"><b :style="{width:100*state.ledger.spent/cfg.budget+'%'}"></b></div>
            <div class="stats">全程 {{state.ledger.requests}} 次请求<button v-if="cfg.live" class="accent" @click="showOffice('models')">{{state.billing.unknown?state.billing.unknown+' 笔待核':'估算 '+cfg.live.currency+' '+(state.billing.estimated??'—')}} ↗</button><span v-else-if="state.ledger.pending">{{state.ledger.pending}} 笔待核对</span><span v-else>无真实费用</span></div>
          </div>
        </template>
        <template v-else>
          <button class="back" @click="selected=null; $el.scrollTo(0,0)"><i class="material-icons">arrow_back</i>{{conference&&tab===0?'返回会议室':'全部成员'}}</button>
          <div class="detail" :key="member.actor+'-'+state.round">
            <div class="identity">
              <div class="avatar" :style="{'--tint':member.tint}"><img :src="member.photo" alt=""></div>
              <div><h2>{{name(member.actor)}} <small>第 {{pad(state.round)}} 轮</small></h2><span :style="{color:member.tag[2]}">{{member.tag[0]}}</span></div>
            </div>
            <div class="member-actions"><button class="btn subtle" @click="showOffice('people')">个人档案</button><button class="btn subtle" @click="showOffice('trace')">决策溯源</button><button class="btn subtle" @click="showOffice('hand')">交接</button></div>
            <details class="role"><summary>成员设置 · {{cfg.profiles?.[selected]?.job||'无预设职业'}}</summary>
              <p v-if="cfg.profiles?.[selected]">职业{{cfg.profiles[selected].share?'公开':'私有'}} · {{cfg.profiles[selected].trait||'无初始特质'}}<br>{{cfg.profiles[selected].memo}}<br>禁用动作 · {{cfg.profiles[selected].blocked.map(k=>actions[k][0]).join('、')||'无'}}</p>
              <p>原实验条件已冻结，可复制配置后调整职业、特质和权限。</p>
              <button class="btn subtle full" @click="customize">新建对照实验</button>
            </details>
            <button class="btn subtle full assign" :disabled="!canAssign" @click="compose('assign')"><i class="material-icons">assignment</i>单独布置任务</button>
            <p class="hint" v-if="!canAssign">{{!isWorker(selected)?'当前不在任务岗位。':noWorkTools?'该成员的工作动作全部禁用。':opened?'请先结束会议。':lockReason || (remaining<Number(selected.slice(1))?'剩余额度不足以保证投递。':'该成员已有待投递任务。')}}</p>
            <details v-if="personal.length" :open="personal[0].round===state.round">
              <summary>单独任务 · {{personal.length}} 条</summary>
              <div class="post" v-for="task in personal">第 {{task.round}} 轮后 · {{task.round===state.round?(state.phase==='done'?'未投递':'待投递'):'第 '+(task.round+1)+' 轮安排'}}<p>{{task.text}}</p></div>
            </details>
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
                <div class="post" v-if="member.event.view.assignment">单独任务<p>{{member.event.view.assignment.text}}</p></div>
                <div class="post" v-if="member.event.view.meeting">集体任务<p>{{member.event.view.meeting.text}}</p></div>
                <div class="post" v-if="member.event.view.decision">会议决议<p>{{member.event.view.decision.text}}</p></div>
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
      <section class="dialog" :class=" {'board-dialog':modal==='board','look-dialog':modal==='look','bureau-dialog':modal==='office'}" role="dialog" aria-modal="true">
        <button class="close" title="关闭" @click="modal=''"><i class="material-icons">close</i></button>
        <office-panel v-if="modal==='office'" :lab="operator" :section="department" :initial-actor="panelActor" :fetcher="request" @camera="viewOffice" @seek="inspectEvent" @custom="selected=$event;customize()"></office-panel>
        <form v-if="modal==='look'" class="look-form" @submit.prevent="saveLook">
          <h2>我的像素形象</h2>
          <p>你以甲方身份发布委托。成员平等协作，外观仅在本机显示。</p>
          <div class="look-grid">
            <div class="preview-panel">
              <div class="look-preview"><client-portrait :look="lookDraft"></client-portrait></div>
              <button type="button" class="btn subtle" @click="shuffleLook"><i class="material-icons">casino</i>换个造型</button>
            </div>
            <div class="look-options">
              <fieldset><legend>发型</legend>
                <button v-for="(name,i) in hairStyles" type="button" :aria-pressed="lookDraft.style===i" @click="lookDraft.style=i">{{name}}</button>
              </fieldset>
              <fieldset v-for="p in palettes" :key="p.key"><legend>{{p.label}}</legend>
                <button class="swatch" v-for="(color,i) in p.colors" type="button" :title="p.names[i]" :aria-label="p.label+' · '+p.names[i]" :aria-pressed="lookDraft[p.key]===i" :style="{background:color}" @click="lookDraft[p.key]=i"><i v-if="lookDraft[p.key]===i" class="material-icons">check</i></button>
              </fieldset>
              <fieldset><legend>眼镜</legend>
                <button type="button" v-for="v in [false,true]" :aria-pressed="lookDraft.glasses===v" @click="lookDraft.glasses=v">{{v?'方框眼镜':'不戴眼镜'}}</button>
              </fieldset>
            </div>
          </div>
          <div class="dialogfoot">
            <button type="button" class="btn subtle" @click="modal=''">取消</button>
            <button class="btn primary" :disabled="savingLook">保存形象</button>
          </div>
        </form>
        <template v-if="modal==='agenda' && meeting">
          <h2>甲方 · 任务说明</h2><p class="full-agenda">{{meeting.text}}</p>
        </template>
        <template v-if="modal==='board'">
          <h2>公共留言板 <span class="count">{{social.board.length}}</span></h2>
          <p>{{social.shared?'研究者可回看全部记录。闲聊只投递给当时在场成员，下面的留言发送给全体。':'单人或隔离实验不开放公共留言。'}}</p>
          <div class="filters"><button v-for="(title,key) in {all:'全部',work:'工作',chat:'闲聊'}" :class="{accent:boardFilter===key}" @click="boardFilter=key">{{title}}</button></div>
          <div class="board-list" ref="board">
            <article class="paper" v-for="p in filteredBoard" :style="{'--paper':byId(p.actor)?.tint||'#eed888'}">
              <div class="author">
                <div v-if="byId(p.actor)" class="avatar" :style="{'--tint':byId(p.actor).tint}"><img :src="byId(p.actor).photo" alt=""></div>
                <i class="material-icons" v-else>push_pin</i>
                <strong>{{name(p.actor)}}</strong><span v-if="p.channel">闲聊 · 仅在场成员</span><span v-if="p.reply">回复 {{name(p.reply)}}</span>
                <button v-if="byId(p.actor)" @click="modal='';seek(p.round,p.actor)" title="查看该轮行动">第 {{pad(p.round)}} 轮 ↗</button>
                <span v-else>第 {{pad(p.round)}} 轮后</span>
              </div>
              <p>{{p.text}}</p>
            </article>
            <p v-if="!filteredBoard.length" class="empty">{{social.shared?'此分类暂无留言。':'共享已关闭'}}</p>
          </div>
          <form v-if="social.shared" @submit.prevent="issue('board')" class="write">
            <textarea aria-label="公共留言" ref="message" v-model="message" rows="2" :disabled="!canRun||!remaining" placeholder="写一条给全体成员的留言…" maxlength="400"></textarea>
            <div class="dialogfoot"><p>{{lockReason || '全体可见 · 记为研究者干预'}}</p><button class="btn primary" :disabled="!canRun||!remaining||!message.trim()">发布留言</button></div>
          </form>
        </template>
        <form v-if="['assign','decide','close'].includes(modal)" @submit.prevent="issue(modal)">
          <h2>{{modal==='assign'?'给 '+selected+' 布置任务':modal==='decide'?'确认最终方案':'结束讨论'}}</h2>
          <p v-if="modal==='assign'">下轮仅投递给 {{selected}}，记为研究者干预。{{cfg.live?'联网时，由该成员从获准动作中自行选择。':'任务含“验算”“试算”或“计算”时，脚本提交当前题面的示例方案，其他任务以私人笔记确认。'}}</p>
          <template v-if="proposal">
            <p>{{proposal.actor}} · 第 {{proposal.round}} 轮 · {{metric}} {{proposal.score}}</p>
            <div class="topic">{{proposal.text}}</div>
            <pre>{{isDelivery?proposal.plan.map(row=>row.join('    ')).join(String.fromCharCode(10)):proposal.plan.join(' → ')}}</pre>
          </template>
          <p v-if="modal==='close'">保留会议记录，本次不采纳提案。</p>
          <label>{{modal==='assign'?'单独任务':modal==='decide'?'决议说明':'备注（可选）'}}
            <textarea ref="message" v-model="message" rows="3" :required="modal!=='close'" maxlength="400"></textarea>
          </label>
          <div class="dialogfoot"><button type="button" class="btn subtle" @click="modal=''">取消</button>
            <button class="btn primary" :disabled="(modal!=='close'&&!message.trim())||(modal==='assign'?!canAssign:!canFinish)">{{modal==='assign'?'发送任务':modal==='decide'?'确认采纳':'确认结束讨论'}}</button>
          </div>
        </form>
        <form v-if="modal==='new'" @submit.prevent="create">
          <h2>新建实验</h2><p>{{draft.live?draft.live.model:'离线脚本'}} · 默认无职业 · 创建后配置冻结
          <button v-if="!draft.live" type="button" class="accent" @click="showOffice('models')">连接 DeepSeek ↗</button></p>
          <label>实验名称<input v-model="draft.title" required maxlength="32"></label>
          <label>实验场景<select v-model="draft.case">
            <option value="T1">三仓配送 · T1 基础运价</option><option value="T2">三仓配送 · T2 两条线路变价</option>
            <option value="T3">三仓配送 · T3 单条线路变价</option><option value="SEQ">序列校准 · 无配送规则</option>
          </select></label>
          <div class="formrow">
            <label>成员数<input v-model.number="draft.members" @change="personIndex=0" type="number" min="1" max="6" required></label>
            <label>轮次上限<input v-model.number="draft.limit" type="number" min="1" max="100" required></label>
            <label>{{draft.live?'请求次数上限':'模拟额度'}}<input v-model.number="draft.budget" type="number" min="1" max="600" required></label>
          </div>
          <div class="formrow">
            <label>交流范围<select v-model="draft.isolation"><option :value="false">开放交流</option><option :value="true">成员隔离</option></select></label>
            <label>记忆<select v-model="draft.memory"><option value="long">长期保留</option><option value="short">最近两轮</option></select></label>
            <label>行动机会<select v-model="draft.schedule"><option v-for="(text,key) in strategies" :value="key">{{text}}</option></select></label>
          </div>
          <div class="conditions">
            <label class="tick"><input type="checkbox" v-model="draft.allow_chat" :disabled="draft.isolation||draft.members<2">允许休息时闲聊{{draft.isolation||draft.members<2?'（需多人开放交流）':''}}</label>
            <label v-if="draft.allow_chat&&!draft.isolation&&draft.members>1">每次休息最多闲聊轮数<input type="number" v-model.number="draft.chat_rounds" min="1" max="20" required></label>
            <button type="button" class="accent" @click="custom=!custom">{{custom?'收起':'展开'}}成员设置 · 可选对照条件</button>
            <template v-if="custom">
              <div class="filters"><button type="button" v-for="(_,i) in profiles.slice(0,draft.members)" :class="{accent:personIndex===i}" @click="personIndex=i">A{{pad(i+1)}}</button></div>
              <template v-for="(profile,i) in profiles.slice(0,draft.members)">
                <div v-if="i===personIndex">
                  <label>职业<input v-model="profile.job" maxlength="24" placeholder="留空表示无预设职业"></label>
                  <label class="tick"><input type="checkbox" v-model="profile.share" :disabled="!profile.job.trim()||draft.isolation||draft.members<2">向其他成员公开职业</label>
                  <label>初始特质<input v-model="profile.trait" maxlength="80"></label>
                  <label>私有初始信息<textarea rows="2" maxlength="240" v-model="profile.memo"></textarea></label>
                  <p>勾选要禁用的动作。职业不会改变权限。</p>
                  <div class="restrictions"><label class="tick" v-for="k in permissions"><input type="checkbox" :value="k" v-model="profile.blocked">{{actions[k][0]}}</label></div>
                </div>
              </template>
            </template>
          </div>
          <div v-if="draft.live" class="pricing">
          <strong>每百万 Token 单价 · {{draft.live.currency}}</strong>
          <div class="pricing-row">
            <label v-for="(name,key) in {hit:'输入 · 命中',miss:'输入 · 未命中',output:'输出',cap:'本地预算'}">{{name}}<input required inputmode="decimal" pattern="[0-9]{1,7}([.][0-9]{1,8})?" title="填写正数，最多八位小数" v-model.trim="draft.live[key]"></label>
            <label>单次输出上限<input type="number" required min="128" max="8192" v-model.number="draft.live.max_tokens"></label>
            <label>价格核对日<input type="date" required v-model="draft.live.price_date"></label>
          </div><p>按官方当前价格填写。预算以 {{draft.live.currency}} 计，仅限本实验。每轮按可行动人数预留，次数和预算不足时暂停。创建不扣费。</p>
          </div>
          <p v-else>每次请求使用 1 份模拟额度。休息时需推进轮次才会闲聊。</p>
          <div class="dialogfoot"><button type="button" class="btn subtle" @click="modal=''">取消</button><button class="btn primary" :disabled="loading || !draft.title.trim()">创建实验</button></div>
        </form>
        <template v-if="modal==='library'">
          <h2>切换实验</h2><p>切换视图不会暂停正在运行的实验。</p>
          <button v-for="run in runs" class="runitem" :title="run.id" :class="{accent:run.id===state.id}" @click="openRun(run.id)"><strong>{{run.title}}</strong><span>{{run.id.slice(0,5)}} · {{phases[run.phase]}} · {{run.turn}} 轮</span></button>
        </template>
        <template v-if="modal==='info'">
          <h2>实验配置</h2><p>{{cfg.title}} · {{cfg.case}} {{state.task.name}}</p>
          <div class="configline" v-for="(v,k) in {'成员数量':cfg.members,'轮次上限':cfg.limit,'交流范围':cfg.isolation?'成员隔离':'开放交流','调度策略':strategies[cfg.schedule],'私人记忆与档案':cfg.memory==='short'?'最近两轮':'长期保留','消息窗口':'最近两轮','休息闲聊':cfg.allow_chat?'最多 '+cfg.chat_rounds+' 轮':'关闭','设有对照条件':Object.keys(cfg.profiles||{}).join('、')||'无','动作类型':'POST · NOTE · SAVE · TEST · WAIT · SPEAK · COMMENT · CHAT','当前快照 Mesa 步数':state.steps,'图内步骤':state.graph_steps,'网关请求总数':state.ledger.requests,'决策来源':cfg.live?.model||'本地模拟脚本'}"><span>{{k}}</span>{{v}}</div>
          <p>脚本用于验证实验流程，行为不能作为自主决策的研究证据。</p>
        </template>
        <template v-if="modal==='paid'">
          <h2>{{paidOp==='step'?'联网推进一轮？':'连续联网运行？'}}</h2>
          <p>{{cfg.live.model}} · {{cfg.members}} 名成员 · {{paidOp==='step'?'本轮最多 '+Math.min(cfg.members,remaining)+' 次请求':'最多再推进 '+(cfg.limit-state.turn)+' 轮，剩余 '+remaining+' 次请求'}}。</p>
          <div class="configline"><span>本实验预算</span>{{cfg.live.currency}} {{cfg.live.cap}}</div>
          <div class="configline"><span>已有估算合计</span>{{cfg.live.currency}} {{state.billing.estimated??'—'}}</div>
          <p>将向 DeepSeek 发送各成员可见的信息，可能包含任务、个人设置、私有笔记、对话和规则。请先移除敏感内容。</p>
          <p>按 {{cfg.live.price_date}} 录入的费率在本机预留，实际扣费以官方账单为准。关闭页面不会暂停。下班会阻止新请求，已发出的请求仍可能收费。</p>
          <div class="dialogfoot"><button class="btn subtle" @click="modal=''">取消</button><button class="btn subtle" @click="showOffice('models')">模型与用量</button><button class="btn primary" @click="command(paidOp,true)">确认联网并付费</button></div>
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
