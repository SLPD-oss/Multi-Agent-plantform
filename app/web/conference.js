// 会议室的外观与表演只读当前快照。没有实验写入、计时器或调度权限。
export const hairStyles = ['短发', '侧分', '长发', '丸子头', '寸头'];
export const palettes = [
  {
    key: 'hair',
    label: '发色',
    colors: ['#29283b', '#704330', '#d39144', '#b4b7cc', '#784d94', '#14586b'],
    names: ['墨黑', '栗棕', '蜜糖', '银灰', '葡萄', '靛青'],
  },
  {
    key: 'skin',
    label: '肤色',
    colors: ['#ffe3c8', '#ffca98', '#e6a16f', '#b9724d', '#804936'],
    names: ['浅杏', '蜜桃', '暖棕', '琥珀', '深棕'],
  },
  {
    key: 'shirt',
    label: '上衣',
    colors: ['#46c9af', '#6fa0fc', '#ff876a', '#f9ba4f', '#ae91f3', '#e3eaf7'],
    names: ['薄荷', '湖蓝', '珊瑚', '向日葵', '紫藤', '月白'],
  },
];

// 统一在 36 × 36 像素网格上绘制，屏幕和编辑器共享同一套图层。颜色只从固定选项中取。
export const ClientPortrait = {
  props: ['look', 'talking'],
  computed: {
    colors() {
      return Object.fromEntries(palettes.map((p) => ['--' + p.key, p.colors[this.look[p.key]]]));
    },
  },
  template: `
  <svg class="portrait" :style="colors" viewBox="0 0 36 36" shape-rendering="crispEdges" aria-hidden="true">
    <g fill="var(--hair)">
      <path v-if="look.style===2" d="M8 9H28V14H30V24H31V29H28V31H8V29H5V25H6V14H8Z"/>
      <path v-if="look.style===3" d="M14 0H22V1H24V3H25V7H22V9H14V7H11V3H12V1H14Z"/>
      <path v-if="look.style===3" fill="var(--shirt)" d="M13 5H23V7H13Z"/>
    </g>
    <path fill="#192336" d="M3 36V32H5V30H9V28H14V25H22V28H27V30H31V32H33V36Z"/>
    <path fill="var(--shirt)" d="M5 36V32H7V31H10V29H26V31H29V32H31V36Z"/>
    <path fill="#ffffff" opacity=".55" d="M6 32H12V33H6ZM24 32H30V33H24Z"/>
    <path fill="#22314b" d="M11 29H15V30H21V29H25V31H23V33H21V34H15V33H13V31H11Z"/>
    <path fill="var(--skin)" d="M15 24H21V31H19V32H17V31H15Z"/>
    <path fill="#6b352b" opacity=".55" d="M15 25H21V29H15Z"/>
    <path fill="#3f2930" d="M8 11H28V16H30V21H28V23H26V25H24V27H21V28H15V27H12V25H10V23H8V21H6V16H8Z"/>
    <path fill="var(--skin)" d="M9 10H27V17H29V20H26V23H25V24H23V26H20V27H16V26H13V24H11V23H10V20H7V17H9Z"/>
    <path opacity=".23" fill="#873f32" d="M10 12H26V15H24V14H13V15H11V21H10V19H8V18H10ZM24 22H26V23H24V25H22V26H20V27H16V26H14V25H20V24H23V23H24Z"/>
    <g fill="var(--hair)">
      <path v-if="look.style===4" d="M8 16V10H10V8H12V6H24V8H26V10H28V16H26V13H24V11H12V13H10V16Z"/>
      <template v-else>
        <path d="M7 16V10H8V8H10V6H12V5H15V4H22V5H25V6H27V8H29V17H26V14H24V11H13V13H11V15H10V18H8V16Z"/>
        <path v-if="look.style===0" d="M8 10V6H11V4H10V3H15V2H21V3H24V5H26V10H21V12H18V14H14V12H12V14H10V10Z"/>
        <path v-if="look.style===1" d="M8 8H11V5H14V3H23V5H25V8H22V10H20V12H18V13H14V14H10V13H8Z"/>
        <path v-if="look.style===2" d="M8 11H14V10H17V13H15V14H12V16H10V23H9V27H7V15H8ZM20 11H24V10H27V27H25V19H26V16H24V14H22V13H20Z"/>
        <path opacity=".19" fill="white" d="M10 9V7H13V6H19V7H15V8H12V9ZM22 7H25V8H22Z"/>
      </template>
    </g>
    <path fill="var(--hair)" d="M12 15H16V16H12ZM20 15H24V16H20Z"/>
    <g fill="#262035" class="eyes">
      <path d="M13 17H15V20H13ZM21 17H23V20H21Z"/>
      <path fill="white" d="M13 17H14V18H13ZM21 17H22V18H21Z"/>
    </g>
    <path v-if="look.glasses" fill="#212a3a" fill-rule="evenodd" d="M8 16H17V17H19V16H28V17H26V20H25V21H20V20H19V18H17V20H16V21H11V20H10V17H8ZM11 17V20H16V17ZM20 17V20H25V17Z"/>
    <path fill="#e5655e" opacity=".65" d="M11 21H14V22H11ZM22 21H25V22H22Z"/>
    <path fill="#713728" d="M16 22H17V23H20V22H21V23H20V24H17V23H16Z"/>
    <path v-if="talking" class="lip" fill="#673641" d="M16 22H21V24H20V25H17V24H16Z"/>
  </svg>`,
};

// 坐标与道具分开。近排椅背永远在人物前，转向电视不会搬动椅子。
// 每个座位的桌面物件相对本人定位，桌面、电脑屏和纸页都按会议桌的等距投影视角画。
const places = [
  [30.9, 64.3, 'book'],
  [47.1, 76.8, 'laptop'],
  [40.7, 57.8, 'book'],
  [56.9, 70.2, 'book'],
  [50.5, 51.2, 'laptop'],
  [66.7, 63.6, 'book'],
];

export function meetingPose(i, speaker, briefing, frame) {
  const [x, y, tool] = places[i],
    near = i % 2 === 1;
  const talk = i === speaker;
  const [sx, sy] = places[speaker] || [x, y];
  // 目光分拍切换，每隔几秒有人在听、有人低头。发言和交接只跟随可见的已提交记录。
  const phase = (Math.floor(frame / 20) + [2, 0, 5, 4, 3, 1][i]) % 7;
  let activity = tool === 'laptop' ? 'type' : phase < 3 ? 'write' : 'read';
  if (briefing && (frame < 50 || phase > 1)) activity = 'watch';
  else if (talk) activity = 'speak';
  else if (speaker >= 0 && (phase === 1 || phase >= 5)) activity = 'listen';
  const watch = activity === 'watch',
    listen = activity === 'listen';
  return {
    x,
    y: near ? y - 2 : y,
    tool,
    near,
    activity,
    sitting: true,
    talk,
    depth: near ? 600 : 400,
    right: watch || (listen ? sx > x : !near),
    rear: watch || (listen ? sy < y : near),
  };
}
