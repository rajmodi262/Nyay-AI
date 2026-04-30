/* ═══════════════════════════════════════════════
   AI OBSERVATORY — D3.js Visualizations
   ═══════════════════════════════════════════════ */

let obsData = null;

async function loadObservatory() {
    try {
        const r = await fetch('/api/observatory');
        obsData = await r.json();
        renderModels(obsData.models);
        renderPipeline(obsData.pipeline);
        renderEmbeddingScatter(obsData.embedding_scatter);
        renderEntityDonut(obsData.entity_breakdown);
        renderKeywords(obsData.keywords);
        renderFusion(obsData.fusion);
        renderQueryLog(obsData.query_log);
        refreshIcons();
    } catch(e) {
        console.error('Observatory load failed', e);
    }
}

function renderModels(models) {
    const el = document.getElementById('obsModels');
    if (!el) return;
    el.innerHTML = models.map(m => `
        <div class="obs-model-card">
            <div class="obs-model-name">${escapeHTML(m.name)}</div>
            <div class="obs-model-type">${escapeHTML(m.type)}</div>
            <div class="obs-model-detail">
                <strong>Provider:</strong> ${escapeHTML(m.provider)}<br>
                <strong>Params:</strong> ${escapeHTML(m.params)}<br>
                ${escapeHTML(m.purpose)}
            </div>
            <div class="obs-model-status ${m.status === 'loading' ? 'loading' : m.status === 'idle' ? 'idle' : ''}">
                <span class="dot"></span> ${m.status.toUpperCase()}
            </div>
        </div>
    `).join('');
}

function renderPipeline(pipeline) {
    const el = document.getElementById('obsPipeline');
    if (!el) return;
    el.innerHTML = pipeline.map((p, i) => `
        ${i > 0 ? '<span class="obs-pipe-arrow">→</span>' : ''}
        <div class="obs-pipe-step">
            <iconify-icon icon="lucide:${p.icon}"></iconify-icon>
            <div>
                <strong>${escapeHTML(p.step)}</strong>
                <span class="pipe-detail">${escapeHTML(p.detail)}</span>
            </div>
        </div>
    `).join('');
}

function renderEmbeddingScatter(points) {
    const container = document.getElementById('obsEmbedding');
    if (!container) return;
    container.innerHTML = '';

    if (!points.length) {
        container.innerHTML = '<div class="obs-empty"><iconify-icon icon="lucide:scan-search"></iconify-icon><br>Upload a document to see the embedding space</div>';
        return;
    }

    const w = container.clientWidth, h = 240;
    const svg = d3.select(container).append('svg').attr('viewBox', `0 0 ${w} ${h}`);

    // Tooltip
    const tooltip = d3.select(container).append('div').attr('class', 'obs-tooltip').style('display', 'none');

    const xScale = d3.scaleLinear().domain([0, 100]).range([30, w - 15]);
    const yScale = d3.scaleLinear().domain([0, 100]).range([h - 20, 15]);

    // Grid lines
    svg.selectAll('.gridX').data(d3.range(0, 101, 25)).enter()
        .append('line').attr('x1', d => xScale(d)).attr('x2', d => xScale(d))
        .attr('y1', 15).attr('y2', h - 20)
        .attr('stroke', 'rgba(255,255,255,0.05)');
    svg.selectAll('.gridY').data(d3.range(0, 101, 25)).enter()
        .append('line').attr('y1', d => yScale(d)).attr('y2', d => yScale(d))
        .attr('x1', 30).attr('x2', w - 15)
        .attr('stroke', 'rgba(255,255,255,0.05)');

    // Colors per document
    const docs = [...new Set(points.map(p => p.doc))];
    const colors = ['#20f5dd', '#f0d961', '#f87171', '#818cf8', '#34d399', '#fb923c'];

    svg.selectAll('.dot').data(points).enter()
        .append('circle').attr('class', 'dot')
        .attr('cx', d => xScale(d.x)).attr('cy', d => yScale(d.y))
        .attr('r', 5).attr('fill', d => colors[docs.indexOf(d.doc) % colors.length])
        .attr('stroke', 'rgba(255,255,255,0.2)').attr('stroke-width', 1)
        .attr('opacity', 0).transition().duration(800).delay((d, i) => i * 30).attr('opacity', 0.8);

    // Hover
    svg.selectAll('.dot')
        .on('mouseover', function(event, d) {
            d3.select(this).attr('r', 8).attr('stroke-width', 2).attr('opacity', 1);
            tooltip.style('display', 'block')
                .html(`<strong>${escapeHTML(d.doc)}</strong><br>${escapeHTML(d.label)}`)
                .style('left', (event.offsetX + 10) + 'px').style('top', (event.offsetY - 10) + 'px');
        })
        .on('mouseout', function() {
            d3.select(this).attr('r', 5).attr('stroke-width', 1).attr('opacity', 0.8);
            tooltip.style('display', 'none');
        });

    // Axis labels
    svg.append('text').attr('x', w / 2).attr('y', h - 2).attr('fill', 'rgba(255,255,255,0.3)')
        .attr('text-anchor', 'middle').attr('font-size', '9px').text('PC1');
    svg.append('text').attr('x', 10).attr('y', h / 2).attr('fill', 'rgba(255,255,255,0.3)')
        .attr('text-anchor', 'middle').attr('font-size', '9px')
        .attr('transform', `rotate(-90, 10, ${h/2})`).text('PC2');
}

function renderEntityDonut(breakdown) {
    const container = document.getElementById('obsEntities');
    if (!container) return;
    container.innerHTML = '';

    const entries = Object.entries(breakdown);
    if (!entries.length) {
        container.innerHTML = '<div class="obs-empty"><iconify-icon icon="lucide:pie-chart"></iconify-icon><br>No entities detected yet</div>';
        return;
    }

    const w = container.clientWidth, h = 240;
    const radius = Math.min(w, h) / 2 - 20;
    const svg = d3.select(container).append('svg').attr('viewBox', `0 0 ${w} ${h}`)
        .append('g').attr('transform', `translate(${w/2}, ${h/2})`);

    const colors = ['#20f5dd', '#f0d961', '#f87171', '#818cf8', '#34d399', '#fb923c', '#e879f9'];
    const color = d3.scaleOrdinal().domain(entries.map(e => e[0])).range(colors);

    const pie = d3.pie().value(d => d[1]).sort(null);
    const arc = d3.arc().innerRadius(radius * 0.55).outerRadius(radius);
    const arcHover = d3.arc().innerRadius(radius * 0.55).outerRadius(radius + 6);

    const tooltip = d3.select(container).append('div').attr('class', 'obs-tooltip').style('display', 'none');

    const slices = svg.selectAll('.slice').data(pie(entries)).enter()
        .append('path').attr('class', 'slice').attr('fill', d => color(d.data[0]))
        .attr('stroke', 'rgba(0,0,0,0.3)').attr('stroke-width', 1)
        .transition().duration(800).attrTween('d', function(d) {
            const i = d3.interpolate({ startAngle: 0, endAngle: 0 }, d);
            return t => arc(i(t));
        });

    // Re-select for events
    svg.selectAll('.slice')
        .on('mouseover', function(event, d) {
            d3.select(this).transition().duration(200).attr('d', arcHover);
            tooltip.style('display', 'block')
                .html(`<strong>${escapeHTML(d.data[0])}</strong><br>Count: ${d.data[1]}`)
                .style('left', (event.offsetX + w/2 + 10) + 'px').style('top', (event.offsetY + h/2) + 'px');
        })
        .on('mouseout', function(event, d) {
            d3.select(this).transition().duration(200).attr('d', arc);
            tooltip.style('display', 'none');
        });

    // Center label
    const total = entries.reduce((s, e) => s + e[1], 0);
    svg.append('text').attr('text-anchor', 'middle').attr('dy', '-0.2em')
        .attr('fill', 'var(--text-main)').attr('font-size', '24px').attr('font-weight', '800')
        .attr('font-family', 'Cabinet Grotesk').text(total);
    svg.append('text').attr('text-anchor', 'middle').attr('dy', '1.2em')
        .attr('fill', 'var(--text-dim)').attr('font-size', '10px').attr('font-weight', '700')
        .attr('letter-spacing', '0.1em').text('ENTITIES');

    // Legend
    const legend = d3.select(container).append('div')
        .style('display', 'flex').style('flex-wrap', 'wrap').style('gap', '8px')
        .style('justify-content', 'center').style('margin-top', '8px');
    entries.forEach(([type, count]) => {
        legend.append('span')
            .style('font-size', '9px').style('display', 'flex').style('align-items', 'center').style('gap', '4px')
            .html(`<span style="width:8px;height:8px;border-radius:50%;background:${color(type)};display:inline-block"></span>${type}`);
    });
}

function renderKeywords(keywords) {
    const container = document.getElementById('obsKeywords');
    if (!container) return;
    container.innerHTML = '';

    if (!keywords.length) {
        container.innerHTML = '<div class="obs-empty"><iconify-icon icon="lucide:text-search"></iconify-icon><br>No keywords indexed yet</div>';
        return;
    }

    const w = container.clientWidth, h = 240;
    const top = keywords.slice(0, 12);
    const maxVal = Math.max(...top.map(k => k[1]));

    const svg = d3.select(container).append('svg').attr('viewBox', `0 0 ${w} ${h}`);
    const barH = 16, gap = 4;
    const labelW = 80;

    top.forEach((kw, i) => {
        const y = i * (barH + gap) + 10;
        const barW = ((w - labelW - 50) * kw[1]) / maxVal;

        // Label
        svg.append('text').attr('x', labelW - 6).attr('y', y + barH / 2 + 4)
            .attr('text-anchor', 'end').attr('fill', 'var(--text-dim)')
            .attr('font-size', '10px').attr('font-weight', '600').text(kw[0]);

        // Bar
        svg.append('rect').attr('x', labelW).attr('y', y)
            .attr('width', 0).attr('height', barH).attr('rx', 3)
            .attr('fill', `hsl(${170 + i * 8}, 80%, 55%)`).attr('class', 'bar')
            .transition().duration(800).delay(i * 60).attr('width', barW);

        // Value
        svg.append('text').attr('x', labelW + barW + 8).attr('y', y + barH / 2 + 4)
            .attr('fill', 'var(--text-dim)').attr('font-size', '10px').attr('font-weight', '700')
            .attr('opacity', 0).transition().delay(i * 60 + 400).attr('opacity', 1).text(kw[1]);
    });
}

function renderFusion(fusion) {
    const el = document.getElementById('obsFusion');
    if (!el) return;

    const items = [
        { label: 'Dense', value: fusion.dense, color: '#20f5dd' },
        { label: 'BM25', value: fusion.sparse, color: '#f0d961' },
        { label: 'Entity', value: fusion.entity, color: '#818cf8' },
    ];

    el.innerHTML = `
        <div class="fusion-bar-wrap">
            ${items.map(item => `
                <div class="fusion-row">
                    <span class="fusion-label" style="color:${item.color}">${item.label}</span>
                    <div class="fusion-bar-bg">
                        <div class="fusion-bar-fill" style="width:${item.value}%; background:${item.color}; color:#000;">
                            ${item.value}%
                        </div>
                    </div>
                </div>
            `).join('')}
        </div>
        <div style="text-align:center; font-size:10px; color:var(--text-dim); margin-top:8px;">
            Hybrid retrieval combines Dense embeddings, BM25 keyword scoring, and Entity graph matching
        </div>
    `;
}

function renderQueryLog(queries) {
    const el = document.getElementById('obsQueryLog');
    if (!el) return;

    if (!queries.length) {
        el.innerHTML = '<div class="obs-empty"><iconify-icon icon="lucide:message-square-dashed"></iconify-icon><br>No queries yet — ask a question to populate this log</div>';
        return;
    }

    el.innerHTML = `
        <div class="obs-query-row" style="font-weight:900; font-size:10px; text-transform:uppercase; letter-spacing:0.1em; color:var(--text-dim); border:none; background:none;">
            <span>Query</span><span style="text-align:center">Sources</span><span style="text-align:right">Time</span>
        </div>
        ${queries.map(q => {
            const time = q.timestamp ? new Date(q.timestamp * 1000).toLocaleTimeString() : '—';
            return `
                <div class="obs-query-row">
                    <span class="obs-query-text">${escapeHTML(q.query)}</span>
                    <span class="obs-query-sources">${q.source_count} src</span>
                    <span class="obs-query-time">${time}</span>
                </div>
            `;
        }).join('')}
    `;
}
