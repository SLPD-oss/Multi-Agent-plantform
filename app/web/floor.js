// 单位为场景宽度的百分之一。每个人沿本人的路线行走，门内为 0，越往房间里距离越大。
// 摄像头不属于这个状态机。所有房间共用同一个时间和六份位置，无论是否放大都继续运行。
const limit = (n, min = 0, max = 1) => Math.max(min, Math.min(n, max));
export const desk = [
  [28, 53],
  [48.5, 50],
  [74, 61.5],
  [19.5, 67.5],
  [41.5, 75],
  [63, 79],
];
export const conference = [
  [30.9, 64.3],
  [47.1, 74.8],
  [40.7, 57.8],
  [56.9, 68.2],
  [50.5, 51.2],
  [66.7, 61.6],
];
const rest = [
  [35, 42],
  [48.5, 56],
  [54.8, 50.5],
  [43, 79],
  [56.6, 61.5],
  [80.5, 61.7],
];
// 3 是过门通道，4 在公司外，5 为人事工位，6 为甲方接待区，7 是同一人事室内的交接席。
export const outside = 4;
const guests = [
  [46, 58],
  [55, 61],
  [65, 66],
  [40, 69],
  [51, 74],
  [60, 79],
];
// 人事室的椅子和人物使用同一组落脚点。第一位来访者在桌前，其余依次等候。
// 等候区有三把椅子，满座时最后两位站在窗侧，不占门口和交接席。
export const hrSeat = [33.8, 52.8];
export const hrChairs = [
  [48, 61.3],
  [55, 81.6],
  [62, 76.9],
  [69, 72.2],
];
const handover = [...hrChairs, [39, 71], [29, 65.1]];
const station = [desk, conference, rest, [], [], Array(6).fill(hrSeat), guests, handover];
// 这三点是所有房间共用的门槛、门前和走道入口。
const portal = [
  [70.25, 46],
  [68.9, 47.7],
  [65.5, 50.3],
];
const aisle = [
  [61.8, 52.5],
  [57.8, 56.6],
  [52, 60],
];
const backRow = [
    [61.8, 44.4],
    [55, 41.2],
  ],
  frontRow = [
    [71, 54],
    [75, 57.5],
    [73, 64.5],
  ];
const lanes = [
  [
    [...aisle, [42.2, 60.5], [34, 58], [29, 56]],
    [
      [61.4, 52.5],
      [56, 55],
      [52.3, 54],
    ],
    [
      [64.6, 54.3],
      [63, 59],
      [68, 64.7],
      [74.6, 65.3],
    ],
    [...aisle, [43.5, 62.2], [34, 61.5], [27, 59.2], [21, 57.8], [15, 60.5]],
    [...aisle, [45, 63], [43, 69]],
    [
      [61.7, 53],
      [57.3, 58],
      [58, 63],
      [63.5, 67],
      [66, 73],
    ],
  ],
  [
    [...backRow, [47.8, 44], [36, 52], [29, 57.7]],
    [...frontRow, [61, 73], [52, 78.3]],
    [...backRow, [47.8, 44], [39, 50]],
    [...frontRow, [62, 72.3]],
    [...backRow, [49, 45]],
    [
      [71, 54],
      [74, 57],
      [72, 61],
    ],
  ],
  [
    [
      [62.5, 48],
      [56.8, 44.8],
      [49.4, 43],
      [44.5, 44],
      [38.2, 44],
    ],
    [
      [61, 54],
      [54, 56.4],
    ],
    [[61, 51.6]],
    [
      [63.2, 56],
      [64, 62.5],
      [57, 68],
      [53, 71],
      [50.2, 74],
    ],
    [[62, 55]],
    [
      [69, 54],
      [75, 59],
    ],
  ],
];
// 从工位延伸出的交流路线和休息时的散步路线。中途收到新指令也能原路折返。
const excursions = [
  {},
  {},
  {
    2: [
      [51, 49],
      [47, 47],
    ],
    3: [
      [36, 74.6],
      [27.5, 69.7],
      [19.6, 65.2],
    ],
  },
];
// 两间行政用房共用走廊，进入后分别走向工作台或等候席。
// 从饮水机前绕到办公桌后侧，避开档案柜与桌面。
lanes[5] = Array.from({ length: 6 }, () => [
  [58, 51],
  [50, 49.7],
  [40.7, 44.5],
  [34, 49],
]);
lanes[6] = guests.map(([x, y]) => [
  [62, 53],
  [x + 3, y - 3],
]);
// 先沿桌子右侧的通道走，再从椅子侧面入座。原路退出时不穿越其他座位。
lanes[7] = [
  [
    [59, 54],
    [53, 57.8],
  ],
  [
    [61, 57],
    [56, 67],
    [51, 76],
  ],
  [
    [62, 58],
    [58, 70],
  ],
  [
    [63, 58],
    [65, 68],
  ],
  [
    [61, 57],
    [54, 66],
    [45, 71.5],
  ],
  [
    [61, 57],
    [54, 66],
    [47, 75],
    [37, 76],
    [29, 71],
  ],
];
const len = (a, b) => Math.hypot(a[0] - b[0], (a[1] - b[1]) * 0.747);
function buildRoad(r, i, extra = excursions[r]?.[i] || []) {
  const points = [...portal, ...lanes[r][i], station[r][i]],
    endIndex = points.length - 1;
  points.push(...extra);
  const offset = [0];
  for (let j = 1; j < points.length; j++) offset.push(offset[j - 1] + len(points[j - 1], points[j]));
  return { points, offset, home: offset[endIndex], end: offset.at(-1) };
}
const roads = station.map((row, r) => row.map((_, i) => buildRoad(r, i)));
function pointOn(line, d, dir) {
  const { points, offset } = line;
  let j = 1;
  while (j < offset.length - 1 && offset[j] < d) j++;
  const [x, y] = points[j - 1],
    dx = points[j][0] - x,
    dy = points[j][1] - y;
  const k = limit((d - offset[j - 1]) / (offset[j] - offset[j - 1]));
  return { x: x + dx * k, y: y + dy * k, right: dx * dir >= 0, rear: dy * dir < 0 };
}
const speedOfWalk = 10.5,
  passage = 1.05,
  spacing = 1.03;
// 交接按到达顺序分配位置，离开前保留原路线，切换镜头时不重新排座。
const routeIndex = (p) => (p.room === 7 ? p.slot : p.i);
const seatAt = (p) => (p.room === outside ? 0 : roads[p.room][routeIndex(p)].home);

// 从工位经走道接近对方的工位。只播放已发布的留言，不生成新的对话。
const visitorStops = [
  [21, 55],
  [54, 54],
  [77.5, 68.5],
  [13, 60],
  [47, 78],
  [55, 82],
];
const walkways = [
  [
    [29, 56],
    [35, 59],
  ],
  [[51, 54]],
  [
    [73, 65],
    [64, 66],
    [58, 62],
  ],
  [
    [14, 61],
    [22, 57],
    [29, 58],
  ],
  [
    [44, 69],
    [45, 63],
  ],
  [
    [66, 73],
    [63, 67],
    [58, 63],
  ],
];
function visitRoute(i, host) {
  const via = walkways[i],
    target = walkways[host].slice().reverse();
  const across = i < 3 !== host < 3;
  return buildRoad(0, i, [
    ...via,
    ...(across || Math.abs(i - host) > 1 ? [[47, 61]] : []),
    ...target,
    visitorStops[host],
  ]);
}

export class Floor {
  constructor(targets) {
    this.now = 0;
    this.ready = 0;
    this.visit = null;
    this.nextVisit = 0;
    let nextSeat = 0;
    this.members = targets.map((room, i) => ({
      i,
      room,
      slot: room === 7 ? nextSeat++ : null,
      d: 0,
      target: room,
      dir: 0,
      stride: 0,
      wait: 0,
      enter: 0,
    }));
    for (const p of this.members) p.d = seatAt(p);
  }
  // 来访者到达后，原工位成员才转身。消息来源由外部传入，动画只负责投影。
  converse(visitor, host, lines) {
    const road = visitRoute(visitor, host);
    const start = this.now;
    const arrived = start + (road.end - road.home) / speedOfWalk;
    this.visit = { visitor, host, lines, road, arrived, leave: arrived + 4.6 };
  }
  route(p) {
    return p.room === 0 && this.visit?.visitor === p.i ? this.visit.road : roads[p.room][routeIndex(p)];
  }
  counts() {
    const c = Array(8).fill(0);
    for (const p of this.members) c[p.room]++;
    return c;
  }
  // 新指令只改变目标，不覆写当下坐标。走到一半可转身，已经进入通道的成员从目的房门进来。
  dispatch(targets) {
    if (this.members.every((p) => p.target === targets[p.i])) return;
    const t = this.now;
    this.ready = null;
    if (this.visit) this.visit.leave = t;
    const moving = [];
    for (const p of this.members) {
      p.target = targets[p.i];
      p.wait = t;
      if (p.room === 3) continue;
      if (p.room === p.target) continue;
      // 先到门的人先走。相邻成员分时经过门槛，会议从最后一个人入座才开始。
      const rolling = p.dir !== 0;
      const departure = t + (rolling ? 0 : 0.18 + ((p.i * 7) % 5) * 0.16);
      moving.push({ p, eta: departure + p.d / speedOfWalk });
    }
    let free = t;
    for (const p of this.members) if (p.room === 3) free = Math.max(free, p.enter - passage + spacing);
    for (const { p, eta } of moving.sort((a, b) => a.eta - b.eta)) {
      const slot = Math.max(free, eta);
      if (p.room === outside) {
        // 上班从室外按间隔进门，途中再次下班时只改变终点。
        p.room = 3;
        p.from = outside;
        p.enter = slot + passage;
      } else p.wait = slot - p.d / speedOfWalk;
      free = slot + spacing;
    }
  }
  // 在固定时间步内推进。离开源房间 → 短暂在途 → 穿过目标房门，任何时刻都只属于一个位置。
  advance(seconds) {
    const end = this.now + seconds;
    while (this.now + 1e-8 < end) {
      const dt = Math.min(1 / 60, end - this.now);
      this.now += dt;
      this.tick(dt);
    }
  }
  waypoint(p) {
    if (p.target !== p.room) return 0;
    const road = this.route(p),
      home = road.home;
    if (this.ready === null || road.end === home) return home;
    const s = this.now - this.ready;
    if (p.room === 0 && this.visit?.visitor === p.i && this.now < this.visit.leave) return road.end;
    if (p.room === 2 && p.i === 3 && s % 21 > 1.4 && s % 21 < 11) return road.end;
    if (p.room === 2 && p.i === 2 && s % 19 > 4 && s % 19 < 12) return road.end;
    return home;
  }
  tick(dt) {
    for (const p of this.members) {
      if (p.room === 3) {
        if (this.now + 1e-7 < p.enter) continue;
        if (p.target === 7) {
          const taken = new Set(this.members.filter((q) => q.room === 7).map((q) => q.slot));
          p.slot = handover.findIndex((_, i) => !taken.has(i));
        }
        p.room = p.target;
        p.d = 0;
        p.wait = 0;
      }
      if (p.room === outside) continue;
      const goal = this.waypoint(p),
        delta = goal - p.d;

      p.dir = this.now < p.wait || Math.abs(delta) < 1e-6 ? 0 : Math.sign(delta);
      if (p.dir) {
        const step = p.dir * Math.min(Math.abs(delta), dt * speedOfWalk);
        p.d += step;
        p.stride += Math.abs(step);
      }
      if (p.target !== p.room && p.d < 1e-6) {
        p.from = p.room;
        p.room = 3;
        p.enter = this.now + passage;
        p.d = 0;
        p.dir = 0;
      }
    }
    if (
      this.ready === null &&
      this.members.every((p) => p.room === p.target && Math.abs(p.d - seatAt(p)) < 1e-4)
    ) {
      this.ready = this.now;
    }
    if (this.visit && this.now >= this.visit.leave) {
      const p = this.members[this.visit.visitor];
      if (p.room !== 0 || p.d <= seatAt(p) + 0.001) {
        this.visit = null;
        this.nextVisit = this.now + 3;
      }
    }
  }
  // 仅返回位置与姿态。过门阶段只出现于途中计数，不能同时画在两个房间。
  pose(p) {
    const { i, room, d, dir } = p;
    if (room === 3 || room === outside) return { room, transit: room === 3 };
    const xy = pointOn(this.route(p), d, dir || 1);
    const atHome = Math.abs(d - seatAt(p)) < 0.001;
    const pose = {
      ...xy,
      room,
      visible: limit(d / 2.7),
      walking: !!dir,
      step: Math.floor(p.stride / 1.28) % 4,
      depth: room === 1 ? (xy.y < 52 || !(i % 2) ? 340 : 610) : Math.round(xy.y * 10) + 3,
    };
    if (dir) return pose;
    if (room === 0) {
      const v = this.visit;
      if (v && (i === v.visitor || i === v.host) && this.now >= v.arrived && this.now < v.leave) {
        const target = i === v.host ? visitorStops[v.host] : desk[v.host];
        return { ...pose, rear: false, right: target[0] > xy.x };
      }
      if (atHome) return { ...pose, rear: true, right: i === 0 || i === 3, sitting: true };
    }
    if (room === 5 && atHome) return { ...pose, right: true, rear: false, sitting: true };
    if (room === 7 && atHome)
      return {
        ...pose,
        right: p.slot >= hrChairs.length,
        rear: true,
        sitting: p.slot < hrChairs.length,
        bench: p.slot > 0 && p.slot < hrChairs.length,
        hrSlot: p.slot,
      };
    if (room >= 6 && atHome) return { ...pose, right: false, rear: true };
    if (room === 1 && atHome) return { ...pose, meetingSeat: true };
    if (room === 2 && atHome)
      return {
        ...pose,
        right: [false, true, false, true, false, true][i],
        rear: [true, false, true, false, false, true][i],
      };
    return pose;
  }
  door(r) {
    let open = 0;
    for (const p of this.members) {
      if (p.room === r) open = Math.max(open, limit((10 - p.d) / 5.5));
      if (p.room === 3) {
        const left = p.enter - this.now;
        if (p.target === r) open = Math.max(open, limit((0.67 - left) / 0.44));
        if (p.from === r) open = Math.max(open, limit((left - 0.34) / 0.44));
      }
    }
    return open;
  }
}
