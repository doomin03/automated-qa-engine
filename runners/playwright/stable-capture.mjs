import { setTimeout as delay } from 'node:timers/promises';
import { comparePng } from '../../packages/core/images.mjs';
import { QaError } from '../../packages/core/errors.mjs';

const sensitive = 'input[type="password" i], [autocomplete~="one-time-code" i], [autocomplete~="current-password" i], [autocomplete~="new-password" i], [data-qa-sensitive]';

export async function captureStableImage(page, stability, crop, deadline, signal, secretInputs) {
    const { intervalMs, maxSamples, channelTolerance = 0, maxDiffRatio = 0 } = stability;
    let previous;
    let samples = 0;
    let diffRatio = null;
    const remaining = () => Math.floor(deadline - performance.now());
    const report = () => ({ samples, intervalMs, maxSamples, channelTolerance, maxDiffRatio, diffRatio });
    const unstable = () => ({ blocked: 'CAPTURE_UNSTABLE', stability: report() });
    const isSensitive = async () => secretInputs.size > 0 ||
        (await Promise.all(page.frames().map(frame => frame.locator(sensitive).count()))).some(Boolean);
    try {
        while (samples < maxSamples) {
            if (signal?.aborted) throw new QaError('CANCELLED', 'Capture cancelled', 'run');
            if (previous) {
                if (remaining() <= intervalMs) return unstable();
                await delay(intervalMs, undefined, { signal });
            }
            if (await isSensitive()) return { blocked: 'SENSITIVE_CAPTURE' };
            const timeout = remaining();
            if (timeout <= 0) return unstable();
            const actual = await page.screenshot({ fullPage: false, timeout, animations: 'allow', caret: 'hide' });
            samples++;
            if (await isSensitive()) return { blocked: 'SENSITIVE_CAPTURE' };
            if (previous) {
                if (remaining() <= 0) return unstable();
                const pair = await comparePng(previous, actual, { channelTolerance, crop, cropBoth: true, timeoutMs: Math.max(1, remaining()), signal });
                if (pair.blocked) return { blocked: pair.blocked, stability: report() };
                diffRatio = pair.changedPixels / pair.comparedPixels;
                if (diffRatio <= maxDiffRatio) return { actual, stability: report() };
            }
            previous = actual;
        }
        return unstable();
    } catch (error) {
        if (signal?.aborted) throw new QaError('CANCELLED', 'Capture cancelled', 'run');
        if (error.code === 'TIMEOUT' || error.name === 'TimeoutError') return unstable();
        throw error;
    }
}
