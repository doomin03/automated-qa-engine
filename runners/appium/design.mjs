import { hash } from '../../packages/core/domain/canonical.mjs';
import { comparePng } from '../../packages/core/images.mjs';
import { inspectPng } from '../../packages/core/resources.mjs';
import { QaError } from '../../packages/core/errors.mjs';
import { budget } from './budget.mjs';
import { pngBytes } from './png.mjs';

function rect(value) {
    if (!value || !['x','y','width','height'].every(k => Number.isFinite(value[k])) || value.width < 0 || value.height < 0) return null;
    const { x,y,width,height } = value;
    return { x,y,width,height };
}

export async function observeNative(session, elements, node, {blueprint, resources, timeoutMs, secretInputs, signal}, containsSecrets) {
    const profile = blueprint.target.profile;
    const ref = blueprint.references.find(r => r.id === node.params.reference);
    const image = node.action === 'assertImage';
    const kind = image ? 'image' : 'layout';
    const remaining = budget(timeoutMs);
    const device = { ...session.profile, widthPx:null, heightPx:null, orientation:null, windowRect:null,
        sources:{platform:'session capabilities.platformName',osVersion:'session capabilities.platformVersion',pixelRatio:'session capabilities.pixelRatio',orientation:'driver orientation',windowRect:'W3C window rect',widthPx:'PNG IHDR',heightPx:'PNG IHDR',screenId:'declared',stateId:'declared'},
        screenId:profile.screenId,stateId:profile.stateId,appBuild:null };
    const result = (verdict,reason,extra={}) => ({kind,verdict,reason,profileHash:hash(profile),referenceHash:hash(ref),...extra,
        actual:{device,...extra.actual}});
    if (profile.sensitive || containsSecrets || secretInputs?.size) return result('blocked','SENSITIVE_CAPTURE');
    const check = () => {
        if (signal?.aborted) throw new QaError('CANCELLED','Native observation interrupted','step');
    };
    const request = (path,limit) => {
        check();
        return session.request('GET',path,undefined,remaining(),'step',limit);
    };
    const orientation = async () => {
        const value = await request('/orientation');
        return ['LANDSCAPE','PORTRAIT'].includes(value) ? value : null;
    };
    const abort = () => session.abort();
    check();
    signal?.addEventListener('abort',abort,{once:true});
    try {
        device.orientation=await orientation();
        if (!device.orientation) return result('blocked','PROFILE_UNKNOWN');
        try { device.windowRect=rect(await request('/window/rect')); }
        catch(error) { if(error.code !== 'UNSUPPORTED_CAPABILITY') throw error; }
        const bytes=pngBytes(await request('/screenshot',14*1024*1024));
        let dimensions;
        try { dimensions=inspectPng(bytes); }
        catch { throw new QaError('EVIDENCE_ERROR','Invalid native screenshot','step'); }
        const {width,height}=dimensions;
        device.widthPx=width;
        device.heightPx=height;
        if (device.orientation !== await orientation()) return result('blocked','ORIENTATION_CHANGED');
        const keys=['platform','osVersion','pixelRatio','widthPx','heightPx','orientation'];
        if (keys.some(k=>device[k]==null)) return result('blocked','PROFILE_UNKNOWN');
        if (keys.some(k=>device[k]!==profile[k])) return result('blocked','PROFILE_MISMATCH');
        if (image) {
            const entry=ref.images.find(i=>i.id===node.params.image);
            const baseline=resources.get(entry.path);
            const compared=await comparePng(baseline,bytes,{crop:entry.region==='viewport'?undefined:entry.region,channelTolerance:entry.threshold.channelTolerance,timeoutMs:remaining(),signal});
            if(compared.blocked) return result('blocked',compared.blocked);
            const diffRatio=compared.changedPixels/compared.comparedPixels;
            const pass=diffRatio<=entry.threshold.maxDiffRatio;
            return result(pass?'passed':'failed',pass?'MATCH':'IMAGE_DIFFERENCE',{expected:{maxDiffRatio:entry.threshold.maxDiffRatio},tolerance:entry.threshold,
                actual:{diffRatio,changedPixels:compared.changedPixels,comparedPixels:compared.comparedPixels,unit:'screenshotPx'},
                images:[{role:'baseline',bytes:baseline},{role:'actual',bytes:compared.actual},{role:'diff',bytes:compared.diff}]});
        }
        const rule=ref.measurementRules.find(r=>r.id===node.params.rule);
        const readRect=async alias=>{
            const id=await elements.find(alias,blueprint.selectors,remaining());
            if (!id) throw new QaError('ELEMENT_NOT_FOUND','Native element unavailable','step');
            return rect(await request('/element/'+encodeURIComponent(id)+'/rect'));
        };
        const first=await readRect(rule.selectorId);
        const other=rule.otherSelectorId ? await readRect(rule.otherSelectorId) : null;
        if (!first || (rule.otherSelectorId && !other)) return result('blocked','RECT_UNKNOWN');
        if (device.orientation !== await orientation()) return result('blocked','ORIENTATION_CHANGED');
        const value=rule.metric==='gap.vertical' ? other.y-first.y-first.height :
            rule.metric==='gap.horizontal' ? other.x-first.x-first.width : first[rule.metric.slice(5)];
        const pass=Math.abs(value-rule.expected)<=rule.tolerance;
        return result(pass?'passed':'failed',pass?'MATCH':'LAYOUT_DIFFERENCE',{expected:{value:rule.expected,unit:rule.unit,source:rule.source,metric:rule.metric},tolerance:rule.tolerance,
            actual:{value,unit:'driverUnit',source:'W3C element rect',first,other}});
    } catch(error) {
        check();
        if(error.code==='UNSUPPORTED_CAPABILITY') return result('blocked','NATIVE_OBSERVATION_UNAVAILABLE');
        if(error.code==='ELEMENT_NOT_FOUND') return result('failed','ELEMENT_MISSING');
        throw error;
    } finally { signal?.removeEventListener('abort',abort); }
}
