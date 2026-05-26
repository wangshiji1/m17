class Dashboard {
    constructor() {
        this.currentFilters = {
            terminal: '',
            route: '',
            start_time: '',
            end_time: ''
        };
        this.init();
    }

    init() {
        this.bindEvents();
        this.updateCurrentTime();
        setInterval(() => this.updateCurrentTime(), 1000);
        this.loadOptions();
        this.loadDashboardData();
        this.initCharts();
    }

    bindEvents() {
        document.getElementById('apply-filter').addEventListener('click', () => this.applyFilters());
        document.getElementById('reset-filter').addEventListener('click', () => this.resetFilters());
        document.getElementById('refresh-btn').addEventListener('click', () => this.loadDashboardData());
        document.getElementById('export-report').addEventListener('click', () => this.exportReport());
        document.getElementById('search-container').addEventListener('click', () => this.searchContainer());
        
        document.getElementById('container-search').addEventListener('keypress', (e) => {
            if (e.key === 'Enter') this.searchContainer();
        });
    }

    updateCurrentTime() {
        const now = new Date();
        const timeStr = now.toLocaleString('zh-CN', {
            year: 'numeric',
            month: '2-digit',
            day: '2-digit',
            hour: '2-digit',
            minute: '2-digit',
            second: '2-digit'
        });
        document.getElementById('current-time').textContent = timeStr;
    }

    showLoading() {
        document.getElementById('loading-overlay').classList.add('show');
    }

    hideLoading() {
        document.getElementById('loading-overlay').classList.remove('show');
    }

    async loadOptions() {
        try {
            const [terminals, routes] = await Promise.all([
                api.getTerminalOptions(),
                api.getRouteOptions()
            ]);

            const terminalSelect = document.getElementById('terminal-filter');
            terminalSelect.innerHTML = '<option value="">全部</option>';
            (terminals.data || []).forEach(t => {
                terminalSelect.innerHTML += `<option value="${t}">${t}</option>`;
            });

            const routeSelect = document.getElementById('route-filter');
            routeSelect.innerHTML = '<option value="">全部</option>';
            (routes.data || []).forEach(r => {
                routeSelect.innerHTML += `<option value="${r}">${r}</option>`;
            });
        } catch (error) {
            console.error('加载选项失败:', error);
        }
    }

    applyFilters() {
        this.currentFilters = {
            terminal: document.getElementById('terminal-filter').value,
            route: document.getElementById('route-filter').value,
            start_time: document.getElementById('start-time').value,
            end_time: document.getElementById('end-time').value
        };
        this.loadDashboardData();
    }

    resetFilters() {
        document.getElementById('terminal-filter').value = '';
        document.getElementById('route-filter').value = '';
        document.getElementById('start-time').value = '';
        document.getElementById('end-time').value = '';
        this.currentFilters = {
            terminal: '',
            route: '',
            start_time: '',
            end_time: ''
        };
        this.loadDashboardData();
    }

    async loadDashboardData() {
        this.showLoading();
        try {
            const [metrics, yardAnalysis, gateAnalysis, flowAnalysis, sampleData] = await Promise.all([
                api.getDashboardMetrics(this.currentFilters),
                api.getYardStayAnalysis(this.currentFilters),
                api.getGateEfficiency(this.currentFilters),
                api.getFlowAnalysis(this.currentFilters),
                api.getSampleData(200)
            ]);

            this.updateMetrics(metrics.data);
            this.updateYardCharts(yardAnalysis.data);
            this.updateGateCharts(gateAnalysis.data);
            this.updateFlowCharts(flowAnalysis.data);
            this.updateDataTable(sampleData.data.slice(0, 20));
            
            chartManager.renderMapChart([], sampleData.data || []);

        } catch (error) {
            console.error('加载数据失败:', error);
            this.showError('数据加载失败，请检查后端服务是否正常运行');
        } finally {
            this.hideLoading();
        }
    }

    updateMetrics(metrics) {
        document.getElementById('total-containers').textContent = metrics?.total_containers?.toLocaleString() || '--';
        document.getElementById('total-events').textContent = metrics?.total_events?.toLocaleString() || '--';
        document.getElementById('avg-yard-stay').textContent = metrics?.avg_yard_stay_hours ? 
            `${metrics.avg_yard_stay_hours.toFixed(1)}h` : '--';
        document.getElementById('avg-gate-pass').textContent = metrics?.avg_gate_pass_seconds ? 
            `${metrics.avg_gate_pass_seconds.toFixed(1)}s` : '--';
    }

    updateYardCharts(data) {
        chartManager.renderYardChart(data?.yard_stats || []);
        chartManager.renderYardDistribution(data?.distribution || []);
    }

    updateGateCharts(data) {
        chartManager.renderGateChart(data?.gate_stats || []);
        chartManager.renderGateHourly(data?.hourly_stats || []);
    }

    updateFlowCharts(data) {
        chartManager.renderFlowChart(data?.flow_patterns || []);
        chartManager.renderRouteChart(data?.route_efficiency || []);
    }

    updateDataTable(data) {
        const tbody = document.getElementById('data-table-body');
        if (!data || data.length === 0) {
            tbody.innerHTML = '<tr><td colspan="6" class="loading">暂无数据</td></tr>';
            return;
        }

        tbody.innerHTML = data.map(item => `
            <tr>
                <td>${item.container_id || '-'}</td>
                <td>${item.timestamp || '-'}</td>
                <td>${item.location || '-'}</td>
                <td>${item.status || '-'}</td>
                <td>${item.route || '-'}</td>
                <td>${item.terminal || '-'}</td>
            </tr>
        `).join('');
    }

    async searchContainer() {
        const containerId = document.getElementById('container-search').value.trim();
        if (!containerId) {
            this.showError('请输入集装箱号');
            return;
        }

        this.showLoading();
        try {
            const result = await api.getContainerTrajectory(containerId);
            if (result.data && result.data.length > 0) {
                result.data.forEach(item => item.container_id = containerId);
                chartManager.renderMapChart(result.data);
            } else {
                this.showError('未找到该集装箱的轨迹数据');
                chartManager.renderMapChart([]);
            }
        } catch (error) {
            console.error('查询轨迹失败:', error);
            this.showError('查询失败，请检查箱号是否正确');
        } finally {
            this.hideLoading();
        }
    }

    initCharts() {
        chartManager.renderMapChart([]);
        chartManager.renderYardChart([]);
        chartManager.renderGateChart([]);
        chartManager.renderYardDistribution([]);
        chartManager.renderGateHourly([]);
        chartManager.renderFlowChart([]);
        chartManager.renderRouteChart([]);
    }

    async exportReport() {
        this.showLoading();
        try {
            const format = confirm('点击确定导出PDF，取消导出Excel') ? 'pdf' : 'excel';
            
            const params = new URLSearchParams();
            if (this.currentFilters.terminal) params.append('terminal', this.currentFilters.terminal);
            if (this.currentFilters.route) params.append('route', this.currentFilters.route);
            if (this.currentFilters.start_time) params.append('start_time', this.currentFilters.start_time);
            if (this.currentFilters.end_time) params.append('end_time', this.currentFilters.end_time);
            params.append('report_format', format);
            
            const response = await fetch(`${API_BASE}/report/generate?${params.toString()}`, {
                method: 'POST'
            });
            const result = await response.json();
            
            if (result.status === 'success') {
                this.showNotification(`报表已生成: ${result.file_path}`);
            } else {
                this.showError('报表生成失败');
            }
        } catch (error) {
            console.error('导出报表失败:', error);
            this.showError('报表生成失败，请检查后端服务');
        } finally {
            this.hideLoading();
        }
    }

    showError(message) {
        const notification = document.createElement('div');
        notification.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            background: linear-gradient(135deg, #ef4444, #dc2626);
            color: white;
            padding: 15px 25px;
            border-radius: 8px;
            box-shadow: 0 4px 20px rgba(239, 68, 68, 0.4);
            z-index: 2000;
            animation: slideIn 0.3s ease;
        `;
        notification.textContent = message;
        document.body.appendChild(notification);
        
        setTimeout(() => {
            notification.style.animation = 'slideOut 0.3s ease';
            setTimeout(() => notification.remove(), 300);
        }, 3000);
    }

    showNotification(message) {
        const notification = document.createElement('div');
        notification.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            background: linear-gradient(135deg, #10b981, #059669);
            color: white;
            padding: 15px 25px;
            border-radius: 8px;
            box-shadow: 0 4px 20px rgba(16, 185, 129, 0.4);
            z-index: 2000;
            animation: slideIn 0.3s ease;
        `;
        notification.textContent = message;
        document.body.appendChild(notification);
        
        setTimeout(() => {
            notification.style.animation = 'slideOut 0.3s ease';
            setTimeout(() => notification.remove(), 300);
        }, 3000);
    }
}

const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn {
        from { transform: translateX(100%); opacity: 0; }
        to { transform: translateX(0); opacity: 1; }
    }
    @keyframes slideOut {
        from { transform: translateX(0); opacity: 1; }
        to { transform: translateX(100%); opacity: 0; }
    }
`;
document.head.appendChild(style);

document.addEventListener('DOMContentLoaded', () => {
    new Dashboard();
});