import { meetingMotion } from './meeting-motion.js';

// 主色、暗面、受光面与原办公室六套衣服对应，服装不携带身份或权限。
const outfits = [
  ['#48474e', '#292835', '#64636b'],
  ['#282630', '#161521', '#454456'],
  ['#447ab2', '#284574', '#629bd0'],
  ['#ffcd21', '#d47d08', '#ffe758'],
  ['#528449', '#2e502f', '#75a666'],
  ['#2e406a', '#1d2749', '#52618b'],
];

export const MeetingActor = {
  props: ['figure', 'index', 'clock'],
  computed: {
    pose() {
      return meetingMotion(this.figure, this.index, this.clock.frame);
    },
    colors() {
      const [main, dark, light] = outfits[this.index];
      return { '--coat': main, '--seam': dark, '--light': light };
    },
    shortSleeve() {
      return this.index === 1 || this.index === 2;
    },
    head() {
      const { lean, rise, nod } = this.pose;
      const turn = this.figure.right ? 1 : -1;
      return (
        'translate(' +
        (lean + turn * 0.8) +
        ' ' +
        (rise + nod * 0.65) +
        ') rotate(' +
        turn * nod * 2 +
        ' 0 -65) scale(' +
        (this.figure.flip ? -1 : 1) +
        ' 1)'
      );
    },
    // 固定发际到领口的可见高度。原图的垂臂、站姿和手里的文件夹都在裁剪窗外。
    crop() {
      return (this.figure.rear ? [35, 33, 37, 33, 39, 33] : [38, 34, 39, 35, 39, 36])[this.index];
    },
    arms() {
      return this.pose.arms.map(({ shoulder, elbow, wrist }, side) => {
        const line = 'M' + shoulder + 'L' + elbow + 'L' + wrist;
        const cuff = elbow.map((v, i) => v + (shoulder[i] - v) * 0.35);
        const upper = 'M' + shoulder + 'L' + cuff;
        const pointing = this.figure.activity === 'speak' && side === Number(!this.figure.near);
        return { line, upper, wrist, side, pointing };
      });
    },
  },
  template: `
  <svg class="desk-item" :class="[figure.activity,figure.tool]" :style="colors"
       viewBox="-96 -104 192 104" preserveAspectRatio="none" aria-hidden="true" stroke-linejoin="round">
    <defs>
      <clipPath :id="'desk-edge-'+index">
        <path :d="figure.near?'M-40 -90H40V0H-40Z':'M-40 -90H40V-55L-40 -15Z'"/>
      </clipPath>
    </defs>
    <!-- 同一个坐姿躯干，远排腰部沿桌沿裁切，近排由前景椅背遮挡。 -->
    <g :clip-path="'url(#desk-edge-'+index+')'">
      <g :transform="'translate('+pose.lean+' '+pose.rise+')'">
        <path fill="var(--coat)" stroke="#191a28" stroke-width="2" d="M-15 -25L-14 -56Q-14 -64 -7 -66L-4 -69H7L14 -63L16 -54L14 -17H-14Z"/>
        <path fill="var(--seam)" d="M-14 -20V-55L-9 -59L-6 -38L0 -33L-7 -34L-5 -22Z"/>
        <path fill="#c28261" stroke="#4b312c" d="M-6 -70H7V-61L4 -58L-5 -62Z"/>
        <path v-if="index===0||index===3" fill="var(--light)" stroke="var(--seam)" stroke-width="2" d="M-13 -57L-17 -68L-8 -71L10 -68L14 -61L6 -55Z"/>
        <path v-if="index===0" stroke="#e8dcc7" stroke-width="1.5" d="M2 -57V-47M9 -57V-49"/>
        <path v-if="index===1" stroke="#73ac53" stroke-width="2" d="M-10 -62L-1 -59L10 -63"/>
        <path v-if="index===2" stroke="#7cdbdf" fill="none" d="M0 -48L7 -54L12 -50L4 -43L0 -48L6 -43L11 -53L0 -48"/>
        <path v-if="index>=4" fill="var(--light)" stroke="var(--seam)" d="M-7 -64L7 -60L12 -65L14 -57L7 -40Z"/>
        <path v-if="index===4" fill="#fff9ec" d="M-3 -64L8 -59L11 -65L11 -29H6Z"/>
      </g>
    </g>
    <!-- 远排举书时让书页挡住远臂，近排从背后看，两袖均在纸面前。 -->
    <g v-for="arm in [arms[1],arms[0]]" :key="arm.side" class="arm">
      <template v-if="arm.side===Number(figure.near)">
        <!-- 键盘与近排屏幕在手后；远排的屏幕背面最后盖住指尖。 -->
        <g v-if="figure.tool==='laptop'" :transform="figure.near?'translate(-35 -79)':'translate(26 -33)'">
          <path fill="#222337" stroke="#181b2e" stroke-width="2" d="M-27 2L5 -14L27 -3V0L-6 17L-27 6Z"/>
          <path fill="#a7b7ce" d="M-27 2L5 -14L27 -3L-6 14Z"/>
          <g transform="matrix(1,-.5,1,.5,-19,2)">
            <path fill="#273347" d="M0 0H26V11H0Z"/>
            <path stroke="#8195af" stroke-width=".8" d="M0 3H26M0 6H26M0 9H26M4 0V9M8 0V9M12 0V9M16 0V9M20 0V9M24 0V9"/>
            <path fill="#6e839f" d="M8 12H18V15H8Z"/>
          </g>
          <g v-if="figure.near" transform="matrix(1,-.5,0,1,-27,2)">
            <rect x="-1" y="-23" width="34" height="24" rx="2" fill="#252c3b" stroke="#121927"/>
            <rect x="1" y="-21" width="30" height="20" fill="#245071"/>
            <path fill="#83e6c7" d="M3 -18H16V-16H3ZM3 -13H11V-12H3ZM3 -10H14V-9H3ZM3 -7H10V-6H3Z"/>
            <path fill="#ffcb80" d="M17 -10H20V-4H17ZM21 -13H24V-4H21ZM25 -17H28V-4H25Z"/>
          </g>
        </g>
        <g v-else>
          <path :transform="figure.near?'translate(-36 -80)':'translate(27 -32)'" fill="#38222c" :opacity=".5-pose.lift*.32" d="M-26 2L5 -13L27 -1V4L-5 19L-26 7Z"/>
          <g :transform="pose.paper">
            <rect x="-16" y="-12" width="32" height="26" rx="1" fill="#233852" stroke="#242639" stroke-width="2"/>
            <path fill="#c7a681" d="M-16 -9H16V13H-16Z"/>
            <path fill="#ffedc9" d="M-16 -12H0V12H-16Z"/>
            <path fill="#fffceb" d="M0 -12H16V12H0Z"/>
            <path stroke="#b49c7d" d="M0 -12V12"/>
            <path stroke="#66758d" d="M-13 -7H-3M-13 -3H-4M-13 1H-3M-13 5H-6M3 -7H12M3 -3H10M3 1H12M3 5H10"/>
            <path fill="#f77b54" d="M9 -13H13V-6L11 -8L9 -6Z"/>
            <path v-if="figure.activity==='read'" class="leaf" :opacity="Math.abs(pose.page)===1?0:1" fill="#fff4d2" stroke="#ae926b" :transform="'scale('+pose.page+' 1)'" d="M0 -12Q9 -17 15 -13V10Q8 8 0 12Z"/>
          </g>
        </g>
      </template>
      <g fill="none" stroke-linecap="round">
        <path :d="arm.line" :stroke="shortSleeve?'#542e29':'#191926'" :stroke-width="shortSleeve?9.5:12"/>
        <path :d="arm.line" :stroke="shortSleeve?'#c28263':'var(--seam)'" :stroke-width="shortSleeve?7.5:10"/>
        <path :d="arm.line" transform="translate(0 -1)" :stroke="shortSleeve?'#ffc393':'var(--coat)'" :stroke-width="shortSleeve?6:8"/>
        <path v-if="shortSleeve" :d="arm.upper" stroke="#202036" stroke-width="13"/>
        <path v-if="shortSleeve" :d="arm.upper" stroke="var(--coat)" stroke-width="10"/>
        <path :d="arm.upper" transform="translate(-2 -2)" stroke="var(--light)" stroke-width="3"/>
      </g>
    </g>
    <g v-for="arm in arms" :key="'grip-'+arm.side" stroke-linecap="round">
      <g class="hand" :class="{tap:figure.activity==='type'}" :transform="'translate('+arm.wrist+') scale('+(figure.near?-1:1)+' 1)'">
        <path v-if="arm.pointing" fill="#ffcc9b" stroke="#673e36" stroke-width="1.5" d="M-4 2L-4 -4L-1 -7L1 -6L0 -3L6 -4L9 -7L11 -6L8 0L4 3L-1 4Z"/>
        <g v-else-if="figure.activity==='read'" :transform="'scale('+((arm.side===Number(figure.near))?1:-1)+' 1)'">
          <path fill="#f9b784" stroke="#60372b" stroke-width="1.4" d="M-4 2L-4 -2L-1 -5L2 -5L2 0H5V3L1 5H-2Z"/>
          <path fill="#ffdaae" stroke="#854b34" d="M-2 -1L1 -4L5 -4L5 -2L1 1"/>
        </g>
        <g v-else-if="figure.activity!=='write'||arm.side">
          <path fill="#ffc190" stroke="#65352e" stroke-width="1.4" d="M-4 2L-4 -3L1 -5L6 -4L8 -1L7 2H4L2 4L-2 3Z"/>
          <path fill="none" stroke="#fff0cb" stroke-width="1.4" d="M-1 -3L4 -3L6 -2"/>
          <path fill="none" stroke="#aa6543" d="M6 1L5 0M3 2L2 1"/>
        </g>
        <path v-else fill="#ffc897" stroke="#673e36" stroke-width="1.5" d="M-4 2L-3 -3L1 -5L5 -3L6 1L4 4H-2Z"/>
        <g v-if="figure.activity==='write'&&!arm.side&&pose.lift<0.1" class="pen">
          <path stroke="#302531" stroke-width="4" d="M-5 -12L4 6"/>
          <path stroke="#ffb625" stroke-width="2.4" d="M-5 -12L3 4"/>
          <path stroke="#ff775a" stroke-width="3" d="M-5 -12L-4 -10"/>
          <path stroke="#a05d43" stroke-width="1.2" fill="#ffdbac" d="M-3 -1L0 -3L3 -2L3 0L0 1"/>
        </g>
      </g>
    </g>
    <g v-if="figure.tool==='laptop'&&!figure.near" transform="matrix(1,-.5,0,1,20,-19)">
      <rect x="-1" y="-22" width="34" height="23" rx="2" fill="#56667d" stroke="#1a243a" stroke-width="2"/>
      <path fill="#8596af" d="M0 -21H32V-19H0Z"/>
      <path fill="#adfde6" d="M13 -13H18V-8H13Z"/>
    </g>
    <g :transform="head">
      <svg class="head-crop" x="-32" y="-103" width="64" :height="crop" overflow="hidden">
        <image :href="figure.src" width="64" height="114" preserveAspectRatio="xMidYMin meet"/>
      </svg>
    </g>
  </svg>`,
};
