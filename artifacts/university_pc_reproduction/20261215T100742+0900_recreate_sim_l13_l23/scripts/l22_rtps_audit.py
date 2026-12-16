"""Read-only SEDP topic/endpoint association and unique DATA sequence counts in saved PCAP."""
import collections,json,struct
from ops import ROOT
run=next((ROOT/'evidence/L22/debug').iterdir());topics={};streams=collections.defaultdict(dict);types={}
with (run/'dds.pcap').open('rb') as f:
    f.read(24)
    while header:=f.read(16):
        sec,usec,size,_=struct.unpack('<4I',header);data=f.read(size)
        if data[12:14]!=b'\x08\x00' or data[23]!=17:continue
        start=14+(data[14]&15)*4+8;rtps=data[start:]
        if rtps[:4]!=b'RTPS':continue
        prefix=rtps[8:20];offset=20
        while offset+4<=len(rtps):
            kind,flags=rtps[offset:offset+2];endian='<' if flags&1 else '>'
            length=struct.unpack_from(endian+'H',rtps,offset+2)[0];end=offset+4+length if length else len(rtps)
            body=rtps[offset+4:end];offset=end
            if kind!=0x15 or len(body)<20:continue
            reader,writer=body[4:8],body[8:12];high,low=struct.unpack_from(endian+'iI',body,12);sequence=(high<<32)+low
            key=prefix.hex()+':'+writer.hex();streams[key].setdefault(sequence,sec+usec/1e6)
            if writer!=bytes.fromhex('000003c2') or not flags&4:continue
            position=4+struct.unpack_from(endian+'H',body,2)[0]
            if flags&2:
                while position+4<=len(body):
                    pid,n=struct.unpack_from(endian+'HH',body,position);position+=4
                    if pid==1:break
                    position+=(n+3)&~3
            payload=body[position:]
            if len(payload)<4 or payload[:2] not in [b'\x00\x02',b'\x00\x03']:continue
            pe='<' if payload[1]==3 else '>';pos=4;values={}
            while pos+4<=len(payload):
                pid,n=struct.unpack_from(pe+'HH',payload,pos);pos+=4
                if pid==1:break
                values[pid]=payload[pos:pos+n];pos+=(n+3)&~3
            if 0x5a not in values or 5 not in values:continue
            def string(value):
                n=struct.unpack_from(pe+'I',value)[0];return value[4:4+n].rstrip(b'\0').decode()
            guid=values[0x5a];endpoint=guid[:12].hex()+':'+guid[12:16].hex()
            topics[endpoint]=string(values[5]);types[endpoint]=string(values[7]) if 7 in values else None
result={}
for key,name in topics.items():
    if name not in ['rt/lowstate','rt/lowcmd']:continue
    observed=streams[key];stamps=sorted(observed.values());sequences=sorted(observed)
    result[name]=dict(endpoint_guid=key,type=types[key],unique_data_sequences=len(observed),first_sequence=sequences[0],last_sequence=sequences[-1],
      elapsed_wall_s=stamps[-1]-stamps[0],max_data_wall_gap_s=max(b-a for a,b in zip(stamps,stamps[1:])),meaning='Unique RTPS DATA writer sequence numbers; application deserialization not performed here')
assert set(result)=={'rt/lowstate','rt/lowcmd'} and all(x['unique_data_sequences']>100 for x in result.values()),result
(run/'rtps_lowstate_lowcmd_streams.json').write_text(json.dumps(dict(status='PASS',streams=result,scope='Saved stationary P02 PCAP only; no new publisher or movement'),indent=2))
print(json.dumps(result,indent=2))
