// EdgePulse Dashboard Frontend Logic
let autoRefreshInterval = null;
let isRefreshing = true;

const REFRESH_RATE_MS = 2500;

document.addEventListener("DOMContentLoaded", () => {
    initClock();
    fetchDashboardData();
    startAutoRefresh();

    document.getElementById("manual-refresh").addEventListener("click", () => {
        fetchDashboardData();
    });

    document.getElementById("toggle-autorefresh").addEventListener("click", toggleAutoRefresh);
});

function initClock() {
    function updateClock() {
        const now = new Date();
        document.getElementById("live-clock").textContent = now.toUTCString().slice(17, 25) + " UTC";
    }
    updateClock();
    setInterval(updateClock, 1000);
}

function startAutoRefresh() {
    if (autoRefreshInterval) clearInterval(autoRefreshInterval);
    autoRefreshInterval = setInterval(fetchDashboardData, REFRESH_RATE_MS);
    isRefreshing = true;
    updateRefreshButton();
}

function stopAutoRefresh() {
    if (autoRefreshInterval) clearInterval(autoRefreshInterval);
    autoRefreshInterval = null;
    isRefreshing = false;
    updateRefreshButton();
}

function toggleAutoRefresh() {
    if (isRefreshing) {
        stopAutoRefresh();
    } else {
        startAutoRefresh();
    }
}

function updateRefreshButton() {
    const label = document.getElementById("auto-refresh-label");
    const icon = document.querySelector("#toggle-autorefresh .btn-icon");
    if (isRefreshing) {
        label.textContent = "Pause";
        icon.textContent = "⏸";
    } else {
        label.textContent = "Resume";
        icon.textContent = "▶";
    }
}

async function fetchDashboardData() {
    try {
        const response = await fetch("/api/v1/summary");
        if (!response.ok) throw new Error(`HTTP error ${response.status}`);
        const data = await response.json();
        renderKPIs(data);
        renderSensors(data.sensors || []);
        renderNodes(data.nodes || []);
        renderAlerts(data.recent_alerts || [], data.critical_alerts_count, data.warning_alerts_count);
        renderActivity(data.recent_activity || []);
        document.getElementById("system-status").textContent = "SYSTEM OPERATIONAL";
        document.querySelector(".status-indicator").style.borderColor = "rgba(16, 185, 129, 0.3)";
    } catch (err) {
        console.error("Dashboard fetch error:", err);
        document.getElementById("system-status").textContent = "API DEGRADED";
        document.querySelector(".status-indicator").style.borderColor = "rgba(239, 68, 68, 0.5)";
    }
}

function renderKPIs(data) {
    document.getElementById("kpi-readings").textContent = (data.total_readings || 0).toLocaleString();
    document.getElementById("kpi-sensors").textContent = data.active_sensors_count || 0;
    document.getElementById("kpi-nodes").textContent = `${data.active_nodes_count || 0} / ${data.total_nodes_count || 0}`;
    const totalAlerts = (data.critical_alerts_count || 0) + (data.warning_alerts_count || 0);
    document.getElementById("kpi-alerts").textContent = totalAlerts;
    document.getElementById("sensor-count-badge").textContent = `${data.active_sensors_count || 0} Online`;
}

function renderSensors(sensors) {
    const container = document.getElementById("sensors-container");
    if (!sensors || sensors.length === 0) {
        container.innerHTML = '<div class="empty-state">Waiting for telemetry from edge sensors...</div>';
        return;
    }

    container.innerHTML = sensors.map(sensor => {
        const isAnomaly = sensor.status === "ANOMALY" || sensor.temperature > 35 || sensor.humidity > 75;
        let tempClass = "normal";
        if (sensor.temperature > 35) tempClass = "hot";
        else if (sensor.temperature > 30) tempClass = "warm";

        const humClass = sensor.humidity > 75 ? "hot" : "humid";

        return `
            <div class="sensor-card ${isAnomaly ? 'anomaly' : ''}">
                <div class="sensor-header">
                    <span class="sensor-id">${escapeHtml(sensor.sensor_id)}</span>
                    <span class="sensor-zone-badge">${escapeHtml(sensor.zone)}</span>
                </div>
                <div class="sensor-metrics">
                    <div class="metric-block">
                        <div class="metric-name">Temperature</div>
                        <div class="metric-val ${tempClass}">${sensor.temperature.toFixed(1)}°C</div>
                    </div>
                    <div class="metric-block">
                        <div class="metric-name">Humidity</div>
                        <div class="metric-val ${humClass}">${sensor.humidity.toFixed(1)}%</div>
                    </div>
                </div>
                <div class="sensor-footer">
                    <span class="sensor-status-tag ${isAnomaly ? 'alert' : 'ok'}">${sensor.status || 'NORMAL'}</span>
                    <span>${formatTime(sensor.received_at || sensor.timestamp)}</span>
                </div>
            </div>
        `;
    }).join("");
}

function renderNodes(nodes) {
    const container = document.getElementById("nodes-container");
    if (!nodes || nodes.length === 0) {
        container.innerHTML = '<div class="empty-state">Waiting for Edge Node Agent heartbeats...</div>';
        return;
    }

    container.innerHTML = nodes.map(node => {
        const isOnline = node.status === "ONLINE";
        const cpuPct = Math.min(100, Math.max(0, node.cpu_percent || 0)).toFixed(1);
        const memMb = (node.memory_mb || 0).toFixed(0);

        return `
            <div class="node-item">
                <div class="node-item-header">
                    <div class="node-title-group">
                        <span class="node-name">${escapeHtml(node.node_name)}</span>
                        <span class="sensor-zone-badge">${escapeHtml(node.zone || 'edge')}</span>
                    </div>
                    <span class="node-status-pill ${isOnline ? 'online' : 'offline'}">${node.status}</span>
                </div>
                <div class="node-item-meta">
                    <span>Pod: <code>${escapeHtml(node.pod_name || 'daemonset')}</code></span>
                    <span>Type: <b>${escapeHtml(node.device_type)}</b></span>
                    <span>Beats: <b>${node.heartbeat_count || 1}</b></span>
                    <span>Seen: <b>${node.seconds_since_heartbeat !== undefined ? node.seconds_since_heartbeat + 's ago' : 'just now'}</b></span>
                </div>
                <div class="node-item-bars">
                    <div class="bar-group">
                        <div class="bar-label">
                            <span>CPU Usage</span>
                            <span>${cpuPct}%</span>
                        </div>
                        <div class="bar-track">
                            <div class="bar-fill" style="width: ${cpuPct}%;"></div>
                        </div>
                    </div>
                    <div class="bar-group">
                        <div class="bar-label">
                            <span>Memory Load</span>
                            <span>${memMb} MB</span>
                        </div>
                        <div class="bar-track">
                            <div class="bar-fill" style="width: ${Math.min(100, (memMb / 4096) * 100)}%; background: var(--accent-purple);"></div>
                        </div>
                    </div>
                </div>
            </div>
        `;
    }).join("");
}

function renderAlerts(alerts, critCount, warnCount) {
    document.getElementById("crit-pill").textContent = `${critCount || 0} Critical`;
    document.getElementById("warn-pill").textContent = `${warnCount || 0} Warning`;

    const container = document.getElementById("alerts-container");
    if (!alerts || alerts.length === 0) {
        container.innerHTML = '<div class="empty-state">No active anomalies detected. System operating within normal thresholds.</div>';
        return;
    }

    container.innerHTML = alerts.map(a => {
        const isCritical = a.severity === "CRITICAL";
        return `
            <div class="alert-row ${isCritical ? 'critical' : 'warning'}">
                <div class="alert-row-top">
                    <span class="alert-type-badge">${escapeHtml(a.alert_type)} &bull; ${escapeHtml(a.sensor_id)}</span>
                    <span class="alert-timestamp">${formatTime(a.timestamp)}</span>
                </div>
                <div class="alert-msg">${escapeHtml(a.message)}</div>
            </div>
        `;
    }).join("");
}

function renderActivity(activities) {
    const container = document.getElementById("activity-container");
    if (!activities || activities.length === 0) {
        container.innerHTML = '<div class="terminal-entry empty-state">Awaiting pipeline events...</div>';
        return;
    }

    container.innerHTML = activities.map(item => {
        return `
            <div class="terminal-entry">
                <span class="entry-time">[${formatTime(item.timestamp)}]</span>
                <span class="entry-type">${escapeHtml(item.event_type)}</span>
                <span class="entry-details">${escapeHtml(item.details)}</span>
            </div>
        `;
    }).join("");
}

function formatTime(isoStr) {
    if (!isoStr) return "";
    try {
        const d = new Date(isoStr);
        return d.toLocaleTimeString([], { hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit' });
    } catch {
        return isoStr;
    }
}

function escapeHtml(str) {
    if (str === null || str === undefined) return "";
    return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}
