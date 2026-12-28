// 只把可见活动投影到会议桌上。坐标原点在椅脚，单位是舞台宽 1000 时的一个像素。
// 许可和固定源版本见 docs/third-party.md 与随包分发的 app/web/licenses。
const mix = (a, b, t) => a + (b - a) * t;
const between = (a, b, t) => a.map((v, i) => mix(v, b[i], t));
const ease = (t) => t * t * (3 - 2 * t);

// 从 Godot 4.4 的 SkeletonModification2DTwoBoneIK 移植肩部余弦解。
// 用投影端点直接画前臂，省去第二个局部旋转。超出臂展时伸直，零距离时也不会除零。
export function solveArm(shoulder, target, bend, upper, lower) {
  const [x, y] = shoulder;
  const dx = target[0] - x,
    dy = target[1] - y;
  const aim = Math.atan2(dy, dx);
  const distance = Math.max(Math.abs(upper - lower), Math.min(upper + lower, Math.hypot(dx, dy)));
  const cosine = distance ? (distance ** 2 + upper ** 2 - lower ** 2) / (2 * distance * upper) : 0;
  const angle = aim - bend * Math.acos(Math.min(1, Math.max(-1, cosine)));
  const elbow = [x + upper * Math.cos(angle), y + upper * Math.sin(angle)];
  const wrist = [x + distance * Math.cos(aim), y + distance * Math.sin(aim)];
  return { shoulder, elbow, wrist };
}

// Pixel Agents 的坐姿状态与两帧交替节拍。以累计的 100 毫秒画面拍数计算，
// 每三拍换手一次。保留余拍做按下与松开，暂停、手动切换时都没有独立运行的计时器。
function targets(activity, near, tick) {
  const beat = Math.floor(tick / 3) % 2;
  const press = (beat ? -1 : 1) * [0, 1, 0.65][tick % 3];
  const breath = Math.sin(tick * 0.31);
  const dir = near ? -1 : 1;
  const reading = activity === 'read',
    writing = activity === 'write';
  const engaged = reading || writing || activity === 'type';
  let lean = dir * (engaged ? 3 : 0.5);
  let nod = engaged ? 2 : 0;
  // 第一只手靠观察者，第二只手在远侧。坐席方向只影响目标，不会把桌面文字翻转。
  let hands = near
    ? [
        [-33, -69],
        [-23, -87],
      ]
    : [
        [8, -29],
        [36, -43],
      ];
  let book = near ? [-36, -80] : [27, -32];
  if (reading) {
    book = near ? [-37, -87 + breath] : [24, -49 + breath];
    hands = [
      [book[0] - 15, book[1] + 6],
      [book[0] + 15, book[1] + 5],
    ];
    nod += 0.5 * beat;
  } else if (writing) {
    // 笔尖比握点低六格，一行写完略微提笔，再移回下一行。
    const stroke = tick % 15;
    const u = Math.min(stroke / 11, (15 - stroke) / 4);
    const dx = 10 * u - 5;
    const dy = -dx / 2 + (stroke % 2) - (stroke > 11 ? 2 : 0);
    hands = near
      ? [
          [-37 + dx, -86 + dy],
          [-22, -82],
        ]
      : [
          [21 + dx, -36 + dy],
          [35, -42],
        ];
  } else if (activity === 'type') {
    hands = near
      ? [
          [-41, -76 - 2 * press],
          [-28, -83 + 2 * press],
        ]
      : [
          [18, -31 - 2 * press],
          [31, -37 + 2 * press],
        ];
  } else if (activity === 'speak') {
    // 每次说明都有停顿，抬手时躯干稍向前。另一只手仍搁在桌旁。
    const open = ease(Math.max(0, Math.sin(tick * 0.34)));
    hands[near ? 0 : 1] = near ? [-38 - 5 * open, -69 - 17 * open] : [36 + 5 * open, -44 - 22 * open];
    lean += dir * open * 2;
    nod = -1.5 * open;
  } else if (activity === 'listen') {
    nod = 3 * Math.max(0, Math.cos(tick * 0.31)) ** 4;
  } else {
    nod = -2;
  }
  return { hands, book, lift: Number(reading), lean, nod, breath };
}

export function meetingMotion(figure, index, frame) {
  const { near, activity, previous, changedAt } = figure;
  const tick = frame + index * 7;
  const goal = targets(activity, near, tick);
  const age = frame - changedAt;
  // 先移动手的目标，再求肘部，手腕和道具不会各自沿不同的动画曲线漂移。
  const progress = previous && age < 5 ? ease((age + 1) / 6) : 1;
  const from = progress === 1 ? goal : targets(previous, near, tick - age - 1);
  const lean = mix(from.lean, goal.lean, progress);
  const nod = mix(from.nod, goal.nod, progress);
  const rise = goal.breath * 0.7 + nod * 0.35;
  const lift = mix(from.lift, goal.lift, progress);
  const book = between(from.book, goal.book, progress);
  const arms = goal.hands.map((target, side) => {
    const shoulder = [(side ? 10 : -11) + lean, (side ? -59 : -55) + rise];
    const hand = between(from.hands[side], target, progress);
    // 斜视下朝镜头伸出的手臂投影较短，限制缩短量，避免肘部翻到躯干外侧。
    const reach = Math.hypot(hand[0] - shoulder[0], hand[1] - shoulder[1]);
    const segment = Math.min(25, Math.max(14, reach * (side ? 0.55 : 0.6)));
    return solveArm(shoulder, hand, near && !side ? 1 : -1, segment, segment);
  });
  return {
    arms,
    lean,
    rise,
    nod,
    lift,
    book,
    page: Math.cos(Math.PI * Math.min(1, Math.max(0, ((tick % 26) - 10) / 6))),
    // 同一本书从桌面抬起。封皮、书页、书脊共用仿射投影。
    paper:
      'matrix(1 ' +
      -0.48 * (1 - lift) +
      ' ' +
      0.85 * (1 - lift) +
      ' ' +
      (0.52 + 0.48 * lift) +
      ' ' +
      book.join(' ') +
      ')',
  };
}
