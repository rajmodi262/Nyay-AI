/* ═══════════════════════════════════════════════
   NYAY AI v2 — D3.js Knowledge Graph Visualization
   Interactive force-directed legal entity graph
   ═══════════════════════════════════════════════ */

let graphSvg = null;
let simulation = null;

function cssVar(name) {
    return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}

async function loadGraph() {
    const canvas = document.getElementById('graphCanvas');
    if (!canvas) return;

    try {
        const r = await fetch('/api/knowledge-graph?max=120');
        const data = await r.json();

        if (!data.nodes || data.nodes.length === 0) {
            canvas.innerHTML = '<div style="display:flex;align-items:center;justify-content:center;height:100%;color:var(--text-secondary);font-size:14px">No entities extracted yet. Upload a legal document first.</div>';
            return;
        }

        renderGraph(canvas, data);
    } catch (e) {
        canvas.innerHTML = '<div style="display:flex;align-items:center;justify-content:center;height:100%;color:var(--red)">Failed to load knowledge graph</div>';
    }
}

function renderGraph(container, data) {
    // Clear previous
    container.innerHTML = '';

    const width = container.clientWidth;
    const height = container.clientHeight;

    const svg = d3.select(container)
        .append('svg')
        .attr('width', width)
        .attr('height', height)
        .style('background', 'transparent');

    graphSvg = svg;

    // Zoom behavior
    const g = svg.append('g');
    svg.call(d3.zoom()
        .scaleExtent([0.2, 5])
        .on('zoom', (event) => g.attr('transform', event.transform))
    );

    // Arrow marker for directed edges
    svg.append('defs').append('marker')
        .attr('id', 'arrowhead')
        .attr('viewBox', '0 -5 10 10')
        .attr('refX', 20)
        .attr('refY', 0)
        .attr('markerWidth', 6)
        .attr('markerHeight', 6)
        .attr('orient', 'auto')
        .append('path')
        .attr('d', 'M0,-5L10,0L0,5')
        .attr('fill', cssVar('--text-dim') || 'rgba(255,255,255,0.35)');

    // Force simulation
    simulation = d3.forceSimulation(data.nodes)
        .force('link', d3.forceLink(data.links).id(d => d.id).distance(100))
        .force('charge', d3.forceManyBody().strength(-250))
        .force('center', d3.forceCenter(width / 2, height / 2))
        .force('collision', d3.forceCollide().radius(d => d.size + 5));

    // Links
    const link = g.append('g')
        .selectAll('line')
        .data(data.links)
        .join('line')
        .attr('stroke', cssVar('--border') || 'rgba(200,164,78,0.12)')
        .attr('stroke-width', d => Math.min(d.weight, 3))
        .attr('marker-end', 'url(#arrowhead)');

    // Node groups
    const node = g.append('g')
        .selectAll('g')
        .data(data.nodes)
        .join('g')
        .call(d3.drag()
            .on('start', dragStart)
            .on('drag', dragging)
            .on('end', dragEnd)
        )
        .style('cursor', 'pointer')
        .on('click', (event, d) => {
            // Search for this entity
            toggleGraph();
            const input = document.getElementById('queryInput');
            input.value = `What is ${d.id}?`;
            sendQuery();
        });

    // Node glow filter
    const defs = svg.select('defs');
    const filter = defs.append('filter').attr('id', 'glow');
    filter.append('feGaussianBlur').attr('stdDeviation', '3').attr('result', 'blur');
    filter.append('feMerge')
        .selectAll('feMergeNode')
        .data(['blur', 'SourceGraphic'])
        .join('feMergeNode')
        .attr('in', d => d);

    // Node circles
    node.append('circle')
        .attr('r', d => d.size)
        .attr('fill', d => d.color)
        .attr('opacity', 0.85)
        .attr('filter', 'url(#glow)')
        .on('mouseover', function (event, d) {
            d3.select(this)
                .transition().duration(200)
                .attr('r', d.size * 1.4)
                .attr('opacity', 1);
            tooltip.style('display', 'block')
                .html(`<strong>${d.id}</strong><br>Type: ${d.type}<br>Mentions: ${d.mentions}`)
                .style('left', (event.pageX + 12) + 'px')
                .style('top', (event.pageY - 10) + 'px');
        })
        .on('mouseout', function (event, d) {
            d3.select(this)
                .transition().duration(200)
                .attr('r', d.size)
                .attr('opacity', 0.85);
            tooltip.style('display', 'none');
        });

    // Node labels
    node.append('text')
        .text(d => d.id.length > 18 ? d.id.substring(0, 16) + '…' : d.id)
        .attr('dy', d => d.size + 14)
        .attr('text-anchor', 'middle')
        .attr('fill', cssVar('--text-mid') || 'rgba(255,255,255,0.72)')
        .attr('font-size', '10px')
        .attr('font-family', 'var(--font-mono)')
        .style('pointer-events', 'none');

    // Tooltip
    const tooltip = d3.select(container)
        .append('div')
        .style('position', 'absolute')
        .style('display', 'none')
        .style('background', cssVar('--bg-card') || 'rgba(10,10,10,0.95)')
        .style('border', `1px solid ${cssVar('--border-hi') || 'rgba(200,164,78,0.3)'}`)
        .style('border-radius', '8px')
        .style('padding', '10px 14px')
        .style('font-size', '12px')
        .style('font-family', 'var(--font-mono)')
        .style('color', cssVar('--text-main') || '#e8e4dc')
        .style('pointer-events', 'none')
        .style('z-index', '10')
        .style('backdrop-filter', 'blur(8px)')
        .style('box-shadow', '0 4px 20px rgba(0,0,0,0.4)');

    // Tick
    simulation.on('tick', () => {
        link
            .attr('x1', d => d.source.x)
            .attr('y1', d => d.source.y)
            .attr('x2', d => d.target.x)
            .attr('y2', d => d.target.y);

        node.attr('transform', d => `translate(${d.x},${d.y})`);
    });
}

// Drag handlers
function dragStart(event, d) {
    if (!event.active) simulation.alphaTarget(0.3).restart();
    d.fx = d.x;
    d.fy = d.y;
}

function dragging(event, d) {
    d.fx = event.x;
    d.fy = event.y;
}

function dragEnd(event, d) {
    if (!event.active) simulation.alphaTarget(0);
    d.fx = null;
    d.fy = null;
}

// ═══════════════════════════════════════════════
// FULLSCREEN KNOWLEDGE GRAPH
// ═══════════════════════════════════════════════

let fsSimulation = null;

async function openGraphFullscreen() {
    const overlay = document.getElementById('graphFullscreen');
    const canvas = document.getElementById('graphFullscreenCanvas');
    const statsEl = document.getElementById('graphFsStats');
    const legendEl = document.getElementById('graphFsLegend');
    if (!overlay || !canvas) return;

    overlay.classList.add('visible');
    document.body.style.overflow = 'hidden';

    // Fetch fresh graph data with more nodes for fullscreen
    try {
        const r = await fetch('/api/knowledge-graph?max=200');
        const data = await r.json();

        if (!data.nodes || data.nodes.length === 0) {
            canvas.innerHTML = '<div style="display:flex;align-items:center;justify-content:center;height:100%;color:var(--text-dim);font-size:16px;flex-direction:column;gap:12px"><iconify-icon icon="lucide:network" style="font-size:48px;color:var(--teal)"></iconify-icon>No entities extracted yet. Upload a legal document first.</div>';
            return;
        }

        // Stats
        const typeCount = {};
        data.nodes.forEach(n => { typeCount[n.type] = (typeCount[n.type] || 0) + 1; });
        statsEl.innerHTML = `
            <div class="fs-stat"><span>Nodes:</span><span class="fs-stat-val">${data.nodes.length}</span></div>
            <div class="fs-stat"><span>Links:</span><span class="fs-stat-val">${data.links.length}</span></div>
            <div class="fs-stat"><span>Types:</span><span class="fs-stat-val">${Object.keys(typeCount).length}</span></div>
        `;

        // Legend
        const typeColors = {};
        data.nodes.forEach(n => { typeColors[n.type] = n.color; });
        legendEl.innerHTML = Object.entries(typeColors).map(([type, color]) =>
            `<div class="graph-fs-legend-item">
                <div class="graph-fs-legend-dot" style="background:${color}"></div>
                <span>${type} (${typeCount[type]})</span>
            </div>`
        ).join('');

        renderFullscreenGraph(canvas, data);
    } catch (e) {
        canvas.innerHTML = '<div style="display:flex;align-items:center;justify-content:center;height:100%;color:var(--red)">Failed to load knowledge graph</div>';
    }
}

function renderFullscreenGraph(container, data) {
    container.innerHTML = '';

    const width = container.clientWidth;
    const height = container.clientHeight;

    const svg = d3.select(container)
        .append('svg')
        .attr('width', width)
        .attr('height', height)
        .style('background', 'transparent');

    // Zoom
    const g = svg.append('g');
    svg.call(d3.zoom()
        .scaleExtent([0.1, 8])
        .on('zoom', (event) => g.attr('transform', event.transform))
    );

    // Arrow marker
    svg.append('defs').append('marker')
        .attr('id', 'arrowhead-fs')
        .attr('viewBox', '0 -5 10 10')
        .attr('refX', 22)
        .attr('refY', 0)
        .attr('markerWidth', 6)
        .attr('markerHeight', 6)
        .attr('orient', 'auto')
        .append('path')
        .attr('d', 'M0,-5L10,0L0,5')
        .attr('fill', 'rgba(255,255,255,0.25)');

    // Glow filter
    const defs = svg.select('defs');
    const filter = defs.append('filter').attr('id', 'glow-fs');
    filter.append('feGaussianBlur').attr('stdDeviation', '4').attr('result', 'blur');
    filter.append('feMerge')
        .selectAll('feMergeNode')
        .data(['blur', 'SourceGraphic'])
        .join('feMergeNode')
        .attr('in', d => d);

    // Force simulation — wider spread for fullscreen
    fsSimulation = d3.forceSimulation(data.nodes)
        .force('link', d3.forceLink(data.links).id(d => d.id).distance(140))
        .force('charge', d3.forceManyBody().strength(-400))
        .force('center', d3.forceCenter(width / 2, height / 2))
        .force('collision', d3.forceCollide().radius(d => d.size + 8));

    // Links
    const link = g.append('g')
        .selectAll('line')
        .data(data.links)
        .join('line')
        .attr('stroke', 'rgba(255,255,255,0.08)')
        .attr('stroke-width', d => Math.min(d.weight, 3))
        .attr('marker-end', 'url(#arrowhead-fs)');

    // Tooltip
    const tooltip = d3.select(container)
        .append('div')
        .style('position', 'absolute')
        .style('display', 'none')
        .style('background', 'rgba(4,6,11,0.95)')
        .style('border', '1px solid var(--teal)')
        .style('border-radius', '12px')
        .style('padding', '14px 18px')
        .style('font-size', '13px')
        .style('font-family', "'JetBrains Mono', monospace")
        .style('color', '#f1f5f9')
        .style('pointer-events', 'none')
        .style('z-index', '100')
        .style('backdrop-filter', 'blur(12px)')
        .style('box-shadow', '0 8px 32px rgba(0,0,0,0.6), 0 0 20px rgba(32,245,221,0.15)');

    // Node groups
    const node = g.append('g')
        .selectAll('g')
        .data(data.nodes)
        .join('g')
        .call(d3.drag()
            .on('start', (event, d) => { if (!event.active) fsSimulation.alphaTarget(0.3).restart(); d.fx = d.x; d.fy = d.y; })
            .on('drag', (event, d) => { d.fx = event.x; d.fy = event.y; })
            .on('end', (event, d) => { if (!event.active) fsSimulation.alphaTarget(0); d.fx = null; d.fy = null; })
        )
        .style('cursor', 'grab');

    // Circles — bigger for fullscreen
    node.append('circle')
        .attr('r', d => d.size * 1.3)
        .attr('fill', d => d.color)
        .attr('opacity', 0.9)
        .attr('filter', 'url(#glow-fs)')
        .on('mouseover', function(event, d) {
            d3.select(this).transition().duration(200)
                .attr('r', d.size * 1.8).attr('opacity', 1);
            // Highlight connected links
            link.attr('stroke', l =>
                (l.source.id === d.id || l.target.id === d.id) ? d.color : 'rgba(255,255,255,0.04)'
            ).attr('stroke-width', l =>
                (l.source.id === d.id || l.target.id === d.id) ? 3 : 1
            );
            tooltip.style('display', 'block')
                .html(`<strong style="color:${d.color};font-size:15px">${d.id}</strong><br><span style="color:var(--text-dim)">Type:</span> ${d.type}<br><span style="color:var(--text-dim)">Mentions:</span> ${d.mentions}`)
                .style('left', (event.offsetX + 16) + 'px')
                .style('top', (event.offsetY - 16) + 'px');
        })
        .on('mouseout', function(event, d) {
            d3.select(this).transition().duration(200)
                .attr('r', d.size * 1.3).attr('opacity', 0.9);
            link.attr('stroke', 'rgba(255,255,255,0.08)')
                .attr('stroke-width', l => Math.min(l.weight, 3));
            tooltip.style('display', 'none');
        });

    // Labels — fully visible in fullscreen
    node.append('text')
        .text(d => d.id.length > 24 ? d.id.substring(0, 22) + '...' : d.id)
        .attr('dy', d => d.size * 1.3 + 16)
        .attr('text-anchor', 'middle')
        .attr('fill', 'rgba(255,255,255,0.7)')
        .attr('font-size', '11px')
        .attr('font-weight', '600')
        .attr('font-family', "'Satoshi', sans-serif")
        .style('pointer-events', 'none');

    // Tick
    fsSimulation.on('tick', () => {
        link
            .attr('x1', d => d.source.x).attr('y1', d => d.source.y)
            .attr('x2', d => d.target.x).attr('y2', d => d.target.y);
        node.attr('transform', d => `translate(${d.x},${d.y})`);
    });
}

function closeGraphFullscreen() {
    const overlay = document.getElementById('graphFullscreen');
    if (!overlay) return;
    overlay.classList.remove('visible');
    document.body.style.overflow = '';
    if (fsSimulation) { fsSimulation.stop(); fsSimulation = null; }
    document.getElementById('graphFullscreenCanvas').innerHTML = '';
}

// ESC key to close
document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closeGraphFullscreen();
});
