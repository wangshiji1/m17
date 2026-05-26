class ChartManager {
    constructor() {
        this.charts = {};
        this.mapDataCache = null;
        this.currentZoom = 1;
        this.colors = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899', '#06b6d4', '#84cc16'];
        this.performanceThreshold = 500;
    }

    initChart(containerId, option) {
        const dom = document.getElementById(containerId);
        if (!dom) return null;
        
        if (this.charts[containerId]) {
            this.charts[containerId].dispose();
        }
        
        const chart = echarts.init(dom);
        chart.setOption(option);
        this.charts[containerId] = chart;
        
        window.addEventListener('resize', () => chart.resize());
        return chart;
    }

    updateChart(containerId, option) {
        if (this.charts[containerId]) {
            this.charts[containerId].setOption(option, true);
        }
    }

    clusterPoints(points, gridSize = 0.1) {
        const clusters = {};
        points.forEach((point, index) => {
            const lng = point.value?.[0] || point.longitude || 0;
            const lat = point.value?.[1] || point.latitude || 0;
            const gridKey = `${Math.floor(lng / gridSize)}_${Math.floor(lat / gridSize)}`;
            
            if (!clusters[gridKey]) {
                clusters[gridKey] = {
                    count: 0,
                    points: [],
                    centerLng: 0,
                    centerLat: 0
                };
            }
            clusters[gridKey].count++;
            clusters[gridKey].points.push(point);
            clusters[gridKey].centerLng += lng;
            clusters[gridKey].centerLat += lat;
        });
        
        return Object.values(clusters).map(cluster => ({
            ...cluster,
            centerLng: cluster.centerLng / cluster.count,
            centerLat: cluster.centerLat / cluster.count
        }));
    }

    sampleData(data, maxPoints = 1000) {
        if (data.length <= maxPoints) return data;
        
        const step = Math.ceil(data.length / maxPoints);
        return data.filter((_, index) => index % step === 0);
    }

    renderMapChart(trajectoryData = [], allContainersData = []) {
        const useClustering = allContainersData.length > this.performanceThreshold;
        const sampledData = this.sampleData(allContainersData, 2000);
        const clusters = useClustering ? this.clusterPoints(sampledData) : [];
        
        const series = [];
        
        if (useClustering && clusters.length > 0) {
            series.push({
                name: '聚合点',
                type: 'scatter',
                coordinateSystem: 'geo',
                data: clusters.map((cluster, index) => ({
                    name: `聚合点${index + 1}`,
                    value: [cluster.centerLng, cluster.centerLat, cluster.count],
                    count: cluster.count,
                    itemStyle: {
                        color: cluster.count > 50 ? '#ef4444' : 
                               cluster.count > 20 ? '#f59e0b' : '#3b82f6'
                    }
                })),
                symbolSize: function(data) {
                    return Math.min(Math.sqrt(data[2]) * 5 + 10, 40);
                },
                label: {
                    show: true,
                    formatter: function(params) {
                        return params.data.count;
                    },
                    color: '#fff',
                    fontSize: 10
                }
            });
        } else if (sampledData.length > 0) {
            series.push({
                name: '集装箱分布',
                type: 'scatter',
                coordinateSystem: 'geo',
                data: sampledData.map((item, index) => ({
                    name: item.container_id || item.name || 'C' + index,
                    value: [item.longitude || item.value?.[0] || (118 + Math.random() * 2), 
                            item.latitude || item.value?.[1] || (31 + Math.random() * 2)],
                    status: item.status,
                    location: item.location
                })),
                symbolSize: 8,
                large: true,
                largeThreshold: 500,
                itemStyle: {
                    color: '#3b82f6',
                    opacity: 0.7
                }
            });
        }
        
        if (trajectoryData.length > 0) {
            series.push({
                name: '轨迹点',
                type: 'scatter',
                coordinateSystem: 'geo',
                data: trajectoryData.map((item, index) => ({
                    name: item.location || '位置' + (index + 1),
                    value: [item.longitude || (118 + Math.random() * 2), item.latitude || (31 + Math.random() * 2)],
                    time: item.timestamp,
                    status: item.status
                })),
                symbolSize: 15,
                itemStyle: {
                    color: '#ef4444',
                    shadowBlur: 15,
                    shadowColor: '#ef4444',
                    borderWidth: 2,
                    borderColor: '#fff'
                },
                zlevel: 10
            });
            
            series.push({
                name: '轨迹线',
                type: 'lines',
                coordinateSystem: 'geo',
                data: this.generateLines(trajectoryData),
                lineStyle: {
                    color: '#10b981',
                    width: 3,
                    shadowBlur: 10,
                    shadowColor: '#10b981'
                },
                effect: {
                    show: true,
                    period: 4,
                    trailLength: 0.5,
                    symbol: 'arrow',
                    symbolSize: 10
                },
                zlevel: 11
            });
        }
        
        const option = {
            backgroundColor: 'transparent',
            title: {
                text: trajectoryData.length > 0 ? 
                    `集装箱 ${trajectoryData[0]?.container_id || ''} 轨迹追踪` : 
                    `集装箱实时分布${useClustering ? '(已聚合)' : ''}`,
                subtext: trajectoryData.length > 0 ? 
                    `共 ${trajectoryData.length} 个轨迹点` : 
                    `共 ${allContainersData.length} 个集装箱点位`,
                textStyle: { color: '#94a3b8', fontSize: 14 },
                subtextStyle: { color: '#64748b', fontSize: 12 },
                left: 'center',
                top: 10
            },
            tooltip: {
                trigger: 'item',
                formatter: function(params) {
                    if (params.data && params.data.value) {
                        if (params.data.count !== undefined) {
                            return `聚合区域<br/>点位数量: ${params.data.count}<br/>
                                    中心经度: ${params.data.value[0].toFixed(4)}<br/>
                                    中心纬度: ${params.data.value[1].toFixed(4)}`;
                        }
                        return `箱号: ${params.data.name || '未知'}<br/>
                                位置: ${params.data.location || '-'}<br/>
                                经度: ${params.data.value[0].toFixed(4)}<br/>
                                纬度: ${params.data.value[1].toFixed(4)}<br/>
                                时间: ${params.data.time || '-'}<br/>
                                状态: ${params.data.status || '-'}`;
                    }
                    return '';
                }
            },
            geo: {
                map: 'china',
                roam: true,
                zoom: 1.2,
                center: [118.8, 32],
                itemStyle: {
                    areaColor: '#1e3a5f',
                    borderColor: '#3b82f6',
                    borderWidth: 0.5
                },
                emphasis: {
                    itemStyle: {
                        areaColor: '#2c5282'
                    }
                }
            },
            series: series
        };

        const chart = this.initChart('map-chart', option);
        if (chart) {
            chart.on('georoam', (params) => {
                if (params.zoom) {
                    this.currentZoom = params.zoom;
                }
            });
        }
    }

    generateLines(data) {
        const lines = [];
        for (let i = 0; i < data.length - 1; i++) {
            const from = data[i];
            const to = data[i + 1];
            lines.push({
                coords: [
                    [from.longitude || (118 + Math.random() * 2), from.latitude || (31 + Math.random() * 2)],
                    [to.longitude || (118 + Math.random() * 2), to.latitude || (31 + Math.random() * 2)]
                ]
            });
        }
        return lines;
    }

    renderYardChart(yardData = []) {
        const data = yardData.slice(0, 10);
        
        const option = {
            backgroundColor: 'transparent',
            tooltip: {
                trigger: 'axis',
                axisPointer: { type: 'shadow' }
            },
            grid: {
                left: '3%',
                right: '4%',
                bottom: '3%',
                top: '10%',
                containLabel: true
            },
            xAxis: {
                type: 'value',
                axisLine: { lineStyle: { color: '#475569' } },
                axisLabel: { color: '#94a3b8' },
                splitLine: { lineStyle: { color: '#334155' } }
            },
            yAxis: {
                type: 'category',
                data: data.map(item => item.yard_location || '堆场'),
                axisLine: { lineStyle: { color: '#475569' } },
                axisLabel: { color: '#94a3b8' }
            },
            series: [
                {
                    name: '平均停留时长(小时)',
                    type: 'bar',
                    data: data.map(item => item.avg_stay_hours || 0),
                    itemStyle: {
                        color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
                            { offset: 0, color: '#3b82f6' },
                            { offset: 1, color: '#10b981' }
                        ])
                    },
                    label: {
                        show: true,
                        position: 'right',
                        color: '#e2e8f0',
                        formatter: '{c}h'
                    }
                }
            ]
        };

        this.initChart('yard-chart', option);
    }

    renderGateChart(gateData = []) {
        const data = gateData.slice(0, 10);
        
        const option = {
            backgroundColor: 'transparent',
            tooltip: {
                trigger: 'axis',
                axisPointer: { type: 'shadow' }
            },
            legend: {
                data: ['平均通行时间', '通行次数'],
                textStyle: { color: '#94a3b8' },
                top: 0
            },
            grid: {
                left: '3%',
                right: '4%',
                bottom: '3%',
                top: '15%',
                containLabel: true
            },
            xAxis: {
                type: 'category',
                data: data.map(item => item.location || '闸口'),
                axisLine: { lineStyle: { color: '#475569' } },
                axisLabel: { color: '#94a3b8', rotate: 30 }
            },
            yAxis: [
                {
                    type: 'value',
                    name: '秒',
                    nameTextStyle: { color: '#94a3b8' },
                    axisLine: { lineStyle: { color: '#475569' } },
                    axisLabel: { color: '#94a3b8' },
                    splitLine: { lineStyle: { color: '#334155' } }
                },
                {
                    type: 'value',
                    name: '次数',
                    nameTextStyle: { color: '#94a3b8' },
                    axisLine: { lineStyle: { color: '#475569' } },
                    axisLabel: { color: '#94a3b8' },
                    splitLine: { show: false }
                }
            ],
            series: [
                {
                    name: '平均通行时间',
                    type: 'bar',
                    data: data.map(item => item.avg_pass_seconds || 0),
                    itemStyle: { color: '#3b82f6' },
                    yAxisIndex: 0
                },
                {
                    name: '通行次数',
                    type: 'line',
                    data: data.map(item => item.pass_count || 0),
                    itemStyle: { color: '#10b981' },
                    lineStyle: { width: 3 },
                    yAxisIndex: 1
                }
            ]
        };

        this.initChart('gate-chart', option);
    }

    renderYardDistribution(distributionData = []) {
        const option = {
            backgroundColor: 'transparent',
            tooltip: {
                trigger: 'item',
                formatter: '{b}: {c} ({d}%)'
            },
            legend: {
                orient: 'vertical',
                right: 10,
                top: 'center',
                textStyle: { color: '#94a3b8' }
            },
            series: [
                {
                    name: '停留时长分布',
                    type: 'pie',
                    radius: ['40%', '70%'],
                    center: ['40%', '50%'],
                    avoidLabelOverlap: false,
                    itemStyle: {
                        borderRadius: 10,
                        borderColor: '#0f172a',
                        borderWidth: 2
                    },
                    label: { show: false },
                    emphasis: {
                        label: {
                            show: true,
                            fontSize: 14,
                            fontWeight: 'bold',
                            color: '#e2e8f0'
                        }
                    },
                    labelLine: { show: false },
                    data: distributionData.map((item, index) => ({
                        value: item.container_count || 0,
                        name: item.stay_range || '未知',
                        itemStyle: { color: this.colors[index % this.colors.length] }
                    }))
                }
            ]
        };

        this.initChart('yard-distribution', option);
    }

    renderGateHourly(hourlyData = []) {
        const hours = Array.from({ length: 24 }, (_, i) => i + '时');
        const values = Array(24).fill(0);
        
        hourlyData.forEach(item => {
            if (item.hour_of_day !== undefined) {
                values[item.hour_of_day] = item.avg_pass_seconds || 0;
            }
        });

        const option = {
            backgroundColor: 'transparent',
            tooltip: { trigger: 'axis' },
            grid: {
                left: '3%',
                right: '4%',
                bottom: '3%',
                top: '10%',
                containLabel: true
            },
            xAxis: {
                type: 'category',
                data: hours,
                axisLine: { lineStyle: { color: '#475569' } },
                axisLabel: { color: '#94a3b8', fontSize: 10 }
            },
            yAxis: {
                type: 'value',
                name: '秒',
                nameTextStyle: { color: '#94a3b8' },
                axisLine: { lineStyle: { color: '#475569' } },
                axisLabel: { color: '#94a3b8' },
                splitLine: { lineStyle: { color: '#334155' } }
            },
            series: [
                {
                    name: '平均通行时间',
                    type: 'line',
                    smooth: true,
                    data: values,
                    areaStyle: {
                        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                            { offset: 0, color: 'rgba(59, 130, 246, 0.5)' },
                            { offset: 1, color: 'rgba(59, 130, 246, 0.05)' }
                        ])
                    },
                    itemStyle: { color: '#3b82f6' }
                }
            ]
        };

        this.initChart('gate-hourly', option);
    }

    renderFlowChart(flowPatterns = []) {
        const data = flowPatterns.slice(0, 15);
        
        const option = {
            backgroundColor: 'transparent',
            tooltip: {
                trigger: 'axis',
                axisPointer: { type: 'shadow' }
            },
            grid: {
                left: '3%',
                right: '4%',
                bottom: '3%',
                top: '10%',
                containLabel: true
            },
            xAxis: {
                type: 'value',
                axisLine: { lineStyle: { color: '#475569' } },
                axisLabel: { color: '#94a3b8' },
                splitLine: { lineStyle: { color: '#334155' } }
            },
            yAxis: {
                type: 'category',
                data: data.map((_, i) => '路径' + (i + 1)),
                axisLine: { lineStyle: { color: '#475569' } },
                axisLabel: { 
                    color: '#94a3b8',
                    formatter: function(value, index) {
                        const path = data[index]?.path_locations || '';
                        return path.length > 20 ? path.substring(0, 20) + '...' : path;
                    }
                }
            },
            series: [
                {
                    name: '集装箱数量',
                    type: 'bar',
                    data: data.map((item, index) => ({
                        value: item.container_count || 0,
                        itemStyle: {
                            color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
                                { offset: 0, color: this.colors[index % this.colors.length] },
                                { offset: 1, color: this.colors[(index + 1) % this.colors.length] }
                            ])
                        }
                    })),
                    label: {
                        show: true,
                        position: 'right',
                        color: '#e2e8f0'
                    }
                }
            ]
        };

        this.initChart('flow-chart', option);
    }

    renderRouteChart(routeData = []) {
        const data = routeData.slice(0, 10);
        
        const option = {
            backgroundColor: 'transparent',
            tooltip: {
                trigger: 'axis',
                axisPointer: { type: 'shadow' }
            },
            legend: {
                data: ['平均周期(小时)', '集装箱数量'],
                textStyle: { color: '#94a3b8' },
                top: 0
            },
            grid: {
                left: '3%',
                right: '4%',
                bottom: '3%',
                top: '15%',
                containLabel: true
            },
            xAxis: {
                type: 'category',
                data: data.map(item => item.route || '航线'),
                axisLine: { lineStyle: { color: '#475569' } },
                axisLabel: { color: '#94a3b8', rotate: 30 }
            },
            yAxis: [
                {
                    type: 'value',
                    name: '小时',
                    nameTextStyle: { color: '#94a3b8' },
                    axisLine: { lineStyle: { color: '#475569' } },
                    axisLabel: { color: '#94a3b8' },
                    splitLine: { lineStyle: { color: '#334155' } }
                },
                {
                    type: 'value',
                    name: '数量',
                    nameTextStyle: { color: '#94a3b8' },
                    axisLine: { lineStyle: { color: '#475569' } },
                    axisLabel: { color: '#94a3b8' },
                    splitLine: { show: false }
                }
            ],
            series: [
                {
                    name: '平均周期(小时)',
                    type: 'bar',
                    data: data.map(item => item.avg_cycle_hours || 0),
                    itemStyle: { color: '#8b5cf6' },
                    yAxisIndex: 0
                },
                {
                    name: '集装箱数量',
                    type: 'line',
                    data: data.map(item => item.container_count || 0),
                    itemStyle: { color: '#f59e0b' },
                    lineStyle: { width: 3 },
                    yAxisIndex: 1
                }
            ]
        };

        this.initChart('route-chart', option);
    }
}

const chartManager = new ChartManager();