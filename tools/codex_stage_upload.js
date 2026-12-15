// Code-mode controller recipe. Evaluate inside functions.exec with tools/load/store/notify available.
// Uploads ciphertext only; never reads private keys. Set load('repo') to the authorized repository context.
async function uploadChunk(stage,descriptor,index,receiptsKey) {
  const chunk=descriptor.chunks[index], offset=descriptor.chunks.slice(0,index).reduce((a,c)=>a+c.bytes,0);
  const started=new Date().toISOString(), t0=Date.now(), parts=[];
  const sliceSize=750000, count=Math.ceil(chunk.bytes/sliceSize);
  for(let start=0;start<count;start+=4){
    const results=await Promise.allSettled(Array.from({length:Math.min(4,count-start)},(_,n)=>(async()=>{
      const part=start+n, length=Math.min(sliceSize,chunk.bytes-part*sliceSize), position=offset+part*sliceSize;
      const cmd="python3 -c 'import base64,sys; f=open(sys.argv[1],\"rb\"); f.seek(int(sys.argv[2])); b=f.read(int(sys.argv[3])); assert len(b)==int(sys.argv[3]); print(base64.b64encode(b).decode(\"ascii\"))' '"+stage+"/input.cms' "+position+" "+length;
      let result=await tools.exec_command({cmd,yield_time_ms:1000,max_output_tokens:1000000}), output=result.output;
      while(result.exit_code===undefined&&result.session_id){result=await tools.write_stdin({session_id:result.session_id,chars:"",yield_time_ms:1000,max_output_tokens:1000000});output+=result.output;}
      const value=output.trim();
      if(result.exit_code!==0||value.length!==4*Math.ceil(length/3)||!/^[A-Za-z0-9+/]*={0,2}$/.test(value))throw new Error("Slice "+part+" incomplete: "+value.length+"/"+4*Math.ceil(length/3));
      return {part,value};
    })()));
    for(const result of results){if(result.status!=="fulfilled")throw result.reason;parts[result.value.part]=result.value.value;}
  }
  const content=parts.join(""), readFinished=Date.now();
  if(content.length!==4*Math.ceil(chunk.bytes/3))throw new Error("Chunk reconstruction length mismatch");
  const remote=await tools.mcp__codex_apps__github_create_blob({...load("repo"),content,encoding:"base64"});
  const sha=remote.structuredContent?.sha;if(sha!==chunk.git_blob_sha1)throw new Error("Remote SHA mismatch for chunk "+index+": "+sha);
  const ended=Date.now(), receipt={index,expected_sha:chunk.git_blob_sha1,returned_sha:sha,sha256:chunk.sha256,bytes:chunk.bytes,started_at:started,finished_at:new Date().toISOString(),read_tool_wall_seconds:(readFinished-t0)/1000,upload_tool_seconds:(ended-readFinished)/1000,total_seconds:(ended-t0)/1000,slice_raw_bytes:sliceSize,maximum_parallel_reads:4};
  const receipts=load(receiptsKey)||[];receipts.push(receipt);store(receiptsKey,receipts);
  const serialized=JSON.stringify(receipts,null,2)+"\n";
  const cmd="python3 - <<'SAVE_CIPHERTEXT_RECEIPTS'\nfrom pathlib import Path\np=Path("+JSON.stringify(stage+"/remote_upload_receipts.json")+")\np.write_text("+JSON.stringify(serialized)+")\np.chmod(0o600)\nSAVE_CIPHERTEXT_RECEIPTS";
  let saved=await tools.exec_command({cmd,yield_time_ms:1000,max_output_tokens:1000});while(saved.exit_code===undefined&&saved.session_id){saved=await tools.write_stdin({session_id:saved.session_id,chars:"",yield_time_ms:1000,max_output_tokens:1000});}if(saved.exit_code!==0)throw new Error("Receipt persistence failed");
  notify({stage:stage.split("/").pop(),uploaded:index+1,total_chunks:descriptor.chunks.length,bytes:chunk.bytes,seconds:receipt.total_seconds,remote_sha_verified:true});
  return receipt;
}
