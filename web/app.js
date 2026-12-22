const { createApp, nextTick } = Vue;

const COLORS = ['#2f8f83', '#4b7fac', '#d39a43', '#c56b61', '#8b76b3', '#7e9c55'];
const TEXT = '#5e6b77';
const GRID = 'rgba(31, 41, 55, .10)';

const app = createApp({
  data() {
    return {
      loading: true,
      error: '',
      dashboard: null,
      query: '',
      categoryFilter: '',
      rfmColors: COLORS,
      apiMode: false,
      aiQuestion: '',
      aiAnswer: '',
      aiError: '',
      aiLoading: false,
      aiModeLabel: '',
    };
  },
  computed: {
    overview() { return this.dashboard?.overview || {}; },
    rfm() { return this.dashboard?.rfm || { clusters: [] }; },
    books() { return this.dashboard?.books || []; },
    topBooks() { return this.dashboard?.top_books || []; },
    categories() {
      return [...new Set(this.books.map(b => b.category))].sort();
    },
    matchCount() {
      return this.books.filter(b => {
        const q = this.query.toLowerCase();
        const matchQ = !q || b.title.toLowerCase().includes(q) || b.category.toLowerCase().includes(q);
        const matchCat = !this.categoryFilter || b.category === this.categoryFilter;
        return matchQ && matchCat;
      }).length;
    },
    filteredBooks() {
      const q = this.query.toLowerCase();
      return this.books.filter(b => {
        const matchQ = !q || b.title.toLowerCase().includes(q) || b.category.toLowerCase().includes(q);
        const matchCat = !this.categoryFilter || b.category === this.categoryFilter;
        return matchQ && matchCat;
      }).slice(0, 40);
    },
    kpis() {
      const o = this.overview;
      const convert = o.total_events ? (o.total_orders / o.total_events * 100).toFixed(1) : 0;
      const aov = o.total_orders ? o.total_revenue / o.total_orders : 0;
      return [
        { label: '图书总数', value: this.num(o.total_books), hint: `${o.total_categories} 个品类` },
        { label: '行为事件', value: this.num(o.total_events), hint: '浏览 / 加购 / 购买 / 借阅' },
        { label: '成交金额', value: this.money(o.total_revenue), hint: '英镑 £ · 模拟交易' },
        { label: '购买用户', value: this.num(o.total_users), hint: `下单转化率 ${convert}%` },
        { label: '订单数', value: this.num(o.total_orders), hint: `销量 ${this.num(o.total_units)} 本` },
        { label: '平均价格', value: this.money(o.avg_price), hint: '真实图书元数据' },
        { label: '平均评分', value: o.avg_rating, hint: '满分 5 星' },
        { label: '平均客单价', value: this.money(aov), hint: '成交额 / 订单数' },
      ];
    },
    insights() {
      const cats = this.dashboard?.category || [];
      const prices = this.dashboard?.price || [];
      const clusters = this.rfm.clusters || [];
      const totalRevenue = this.overview.total_revenue || 1;
      const topCat = cats[0] || { category: '-', revenue: 0 };
      const topPrice = [...prices].sort((a, b) => b.revenue - a.revenue)[0] || { price_band: '-', revenue: 0 };
      const totalClusterMoney = clusters.reduce((s, c) => s + c.total_monetary, 0) || 1;
      const high = clusters.find(c => c.name === '高价值用户') || { users: 0, total_monetary: 0 };
      const risk = clusters.find(c => c.name === '流失风险用户') || { users: 0 };
      return {
        topCategory: topCat.category,
        topCategoryShare: (topCat.revenue / totalRevenue * 100).toFixed(1),
        topPriceBand: topPrice.price_band,
        highValueUsers: high.users,
        highValueShare: (high.total_monetary / totalClusterMoney * 100).toFixed(1),
        riskUsers: risk.users,
      };
    },
  },
  methods: {
    money(value) {
      const n = Number(value || 0);
      return '£' + n.toLocaleString('en-GB', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    },
    num(value) {
      return Number(value || 0).toLocaleString('en-GB');
    },
    priceBand(price) {
      if (price < 20) return '低于£20';
      if (price < 40) return '£20-40';
      return '£40以上';
    },
    async load() {
      try {
        let res = await fetch('/api/dashboard', { cache: 'no-store' });
        if (res.ok) {
          this.apiMode = true;
          this.dashboard = await res.json();
        } else {
          this.apiMode = false;
          res = await fetch('./data/dashboard.json', { cache: 'no-store' });
          if (!res.ok) throw new Error(`dashboard.json 加载失败：${res.status}`);
          this.dashboard = await res.json();
        }
        this.loading = false;
        await nextTick();
        setTimeout(() => this.initCharts(), 60);
      } catch (e) {
        this.error = `加载失败：${e.message}`;
        this.loading = false;
      }
    },
    async askAI() {
      this.aiLoading = true;
      this.aiError = '';
      this.aiAnswer = '';
      if (!this.apiMode) {
        const o = this.overview;
        const high = (this.rfm.clusters || []).find(c => c.name === '高价值用户') || { users: 0 };
        const risk = (this.rfm.clusters || []).find(c => c.name === '流失风险用户') || { users: 0 };
        this.aiAnswer = `【静态规则版】当前有 1,000 本图书、100,000 条行为事件，成交额 £${Number(o.total_revenue || 0).toLocaleString('en-GB', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}；高价值用户 ${high.users} 人，流失风险用户 ${risk.users} 人。建议优先维护高价值用户，并对流失风险用户做召回。\n\n说明：当前页面运行在静态 GitHub Pages 上，未连接 FastAPI 后端；启动 FastAPI 后可调用 /api/ai/insight 使用 LLM 或后端规则版。`;
        this.aiModeLabel = '静态规则版（未连接 FastAPI）';
        this.aiLoading = false;
        return;
      }
      try {
        const res = await fetch('/api/ai/insight', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ question: this.aiQuestion }),
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        this.aiAnswer = data.answer;
        this.aiModeLabel = data.mode === 'llm' ? 'LLM 实时回答' : 'Mock / 规则版解读';
      } catch (e) {
        this.aiError = `AI 接口调用失败：${e.message}`;
      } finally {
        this.aiLoading = false;
      }
    },
    initCharts() {
      const d = this.dashboard;
      if (!d) return;
      this.makeTrend(d);
      this.makeChannel(d);
      this.makeCategory(d);
      this.makePrice(d);
      this.makeRating(d);
      this.makeRfm(d);
    },
    baseOption() {
      return {
        backgroundColor: 'transparent',
        textStyle: { color: TEXT, fontFamily: 'Segoe UI, Microsoft YaHei' },
        tooltip: {
          backgroundColor: '#fffdf8', borderColor: '#e2dacb',
          textStyle: { color: '#26323a', fontSize: 12 },
        },
        grid: { left: 42, right: 18, top: 26, bottom: 28, containLabel: true },
      };
    },
    chart(id, option) {
      const el = document.getElementById(id);
      if (!el) return;
      const old = echarts.getInstanceByDom(el);
      if (old) old.dispose();
      const c = echarts.init(el);
      c.setOption(option);
    },
    makeTrend(d) {
      const months = d.trend.map(x => x.month.slice(5) + '月');
      this.chart('trendChart', {
        ...this.baseOption(),
        tooltip: { ...this.baseOption().tooltip, trigger: 'axis' },
        legend: { data: ['成交额', '购买用户'], top: 0, right: 4, textStyle: { color: TEXT, fontSize: 10 } },
        xAxis: { type: 'category', data: months, axisLine: { lineStyle: { color: GRID } }, axisLabel: { color: TEXT, fontSize: 10 } },
        yAxis: [
          { type: 'value', name: '£', nameTextStyle: { color: TEXT, fontSize: 9 }, splitLine: { lineStyle: { color: GRID } }, axisLabel: { color: TEXT, fontSize: 9 } },
          { type: 'value', name: '人', nameTextStyle: { color: TEXT, fontSize: 9 }, splitLine: { show: false }, axisLabel: { color: TEXT, fontSize: 9 } },
        ],
        series: [
          { name: '成交额', type: 'bar', data: d.trend.map(x => x.revenue), barWidth: '42%', itemStyle: { borderRadius: [4, 4, 0, 0], color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: '#4b7fac' }, { offset: 1, color: 'rgba(75,127,172,.28)' }]) } },
          { name: '购买用户', type: 'line', yAxisIndex: 1, smooth: true, symbolSize: 5, data: d.trend.map(x => x.buyers), lineStyle: { color: '#2f8f83', width: 2.5 }, itemStyle: { color: '#2f8f83' } },
        ],
      });
    },
    makeChannel(d) {
      this.chart('channelChart', {
        ...this.baseOption(),
        legend: { bottom: 0, textStyle: { color: TEXT, fontSize: 10 }, itemWidth: 8, itemHeight: 8 },
        series: [{
          type: 'pie', radius: ['48%', '72%'], center: ['50%', '46%'],
          label: { color: '#3f4c57', fontSize: 10, formatter: '{b}\n{d}%' },
          labelLine: { length: 8, length2: 8, lineStyle: { color: 'rgba(31,41,55,.25)' } },
          data: d.channel.map(x => ({ name: x.channel.toUpperCase(), value: x.revenue })),
          itemStyle: { borderColor: '#ffffff', borderWidth: 2 },
          color: COLORS,
        }],
      });
    },
    makeCategory(d) {
      const rows = d.category.slice(0, 12).reverse();
      this.chart('categoryChart', {
        ...this.baseOption(),
        grid: { left: 92, right: 22, top: 12, bottom: 18, containLabel: true },
        xAxis: { type: 'value', axisLabel: { color: TEXT, fontSize: 9, formatter: v => '£' + (v / 1000) + 'k' }, splitLine: { lineStyle: { color: GRID } } },
        yAxis: { type: 'category', data: rows.map(x => x.category), axisLabel: { color: '#4b5864', fontSize: 9.5 }, axisLine: { show: false }, axisTick: { show: false } },
        grid: { left: 115, right: 18, top: 10, bottom: 18, containLabel: true },
        series: [{ type: 'bar', data: rows.map(x => x.revenue), barWidth: '52%', itemStyle: { borderRadius: [0, 4, 4, 0], color: new echarts.graphic.LinearGradient(1, 0, 0, 0, [{ offset: 0, color: '#2f8f83' }, { offset: 1, color: 'rgba(75,127,172,.35)' }]) } }],
      });
    },
    makePrice(d) {
      this.chart('priceChart', {
        ...this.baseOption(),
        legend: { bottom: 0, textStyle: { color: TEXT, fontSize: 9 }, itemWidth: 8, itemHeight: 8 },
        series: [{
          type: 'pie', radius: ['45%', '70%'], center: ['50%', '44%'],
          label: { color: TEXT, fontSize: 9, formatter: '{d}%' },
          data: d.price.map(x => ({ name: x.price_band, value: x.revenue })),
          itemStyle: { borderColor: '#ffffff', borderWidth: 2 },
          color: ['#2f8f83', '#4b7fac', '#d39a43'],
        }],
      });
    },
    makeRating(d) {
      const rows = [...d.rating].sort((a, b) => a.rating - b.rating);
      this.chart('ratingChart', {
        ...this.baseOption(),
        tooltip: { ...this.baseOption().tooltip, trigger: 'axis' },
        xAxis: { type: 'category', data: rows.map(x => x.rating + '星'), axisLine: { lineStyle: { color: GRID } }, axisLabel: { color: TEXT, fontSize: 10 } },
        yAxis: { type: 'value', splitLine: { lineStyle: { color: GRID } }, axisLabel: { color: TEXT, fontSize: 9 } },
        series: [{
          type: 'bar', data: rows.map(x => x.book_count), barWidth: '45%',
          itemStyle: { borderRadius: [4, 4, 0, 0], color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: '#d39a43' }, { offset: 1, color: 'rgba(211,154,67,.25)' }]) },
        }],
      });
    },
    makeRfm(d) {
      const rows = d.rfm.clusters || [];
      this.chart('rfmChart', {
        ...this.baseOption(),
        tooltip: { ...this.baseOption().tooltip, trigger: 'axis' },
        legend: { data: ['用户数', '客单价'], top: 0, right: 4, textStyle: { color: TEXT, fontSize: 10 } },
        xAxis: { type: 'category', data: rows.map(x => x.name), axisLine: { lineStyle: { color: GRID } }, axisLabel: { color: TEXT, fontSize: 10, interval: 0 } },
        yAxis: [
          { type: 'value', name: '人', nameTextStyle: { color: TEXT, fontSize: 9 }, splitLine: { lineStyle: { color: GRID } }, axisLabel: { color: TEXT, fontSize: 9 } },
          { type: 'value', name: '£', nameTextStyle: { color: TEXT, fontSize: 9 }, splitLine: { show: false }, axisLabel: { color: TEXT, fontSize: 9 } },
        ],
        series: [
          { name: '用户数', type: 'bar', data: rows.map(x => x.users), barWidth: '38%', itemStyle: { borderRadius: [4, 4, 0, 0], color: '#4b7fac' } },
          { name: '客单价', type: 'line', yAxisIndex: 1, smooth: true, symbolSize: 5, data: rows.map(x => x.avg_monetary), lineStyle: { color: '#c58b28', width: 2.5 }, itemStyle: { color: '#c58b28' } },
        ],
      });
    },
  },
  mounted() {
    this.load();
    window.addEventListener('resize', () => {
      ['trendChart', 'channelChart', 'categoryChart', 'priceChart', 'ratingChart', 'rfmChart'].forEach(id => {
        const el = document.getElementById(id);
        if (el && echarts.getInstanceByDom(el)) echarts.getInstanceByDom(el).resize();
      });
    });
  },
});

app.mount('#app');
