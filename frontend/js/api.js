const API_BASE = 'http://localhost:8000';

class ContainerAPI {
    async get(endpoint, params = {}) {
        const url = new URL(`${API_BASE}${endpoint}`);
        Object.keys(params).forEach(key => {
            if (params[key]) url.searchParams.append(key, params[key]);
        });
        
        const response = await fetch(url.toString());
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        return await response.json();
    }

    async post(endpoint, data = {}) {
        const response = await fetch(`${API_BASE}${endpoint}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        return await response.json();
    }

    async loadData(filePath) {
        return await this.post(`/data/load?file_path=${encodeURIComponent(filePath)}`);
    }

    async getSampleData(limit = 10) {
        return await this.get('/data/sample', { limit });
    }

    async getDashboardMetrics(filters = {}) {
        return await this.get('/dashboard/metrics', filters);
    }

    async getContainerTrajectory(containerId) {
        return await this.get(`/trajectory/${containerId}`);
    }

    async getYardStayAnalysis(filters = {}) {
        return await this.get('/yard/stay-analysis', filters);
    }

    async getGateEfficiency(filters = {}) {
        return await this.get('/gate/efficiency', filters);
    }

    async getFlowAnalysis(filters = {}) {
        return await this.get('/flow/analysis', filters);
    }

    async getTerminalOptions() {
        return await this.get('/options/terminals');
    }

    async getRouteOptions() {
        return await this.get('/options/routes');
    }
}

const api = new ContainerAPI();