import { test, expect } from "@playwright/test";
import {speechRecognitionAvailable,startSpeechRecognition,type SpeechRecognitionCallbacks} from "../../src/chat04/speechRecognition";
import { classifySpeechText, preserveSpeechTranscript, resolveSpeechLocale } from "../../src/chat04/speechLocale";

class FakeRecognition {
 lang=""; continuous=false; interimResults=false; maxAlternatives=0;
 onstart:(()=>void)|null=null; onspeechstart:(()=>void)|null=null; onspeechend:(()=>void)|null=null; onresult:((event:any)=>void)|null=null; onerror:((event:any)=>void)|null=null; onend:(()=>void)|null=null;
 started=false; stopped=false; aborted=false;
 start(){this.started=true;this.onstart?.();}
 stop(){this.stopped=true;this.onend?.();}
 abort(){this.aborted=true;this.onend?.();}
 emit(results:Array<{isFinal:boolean;transcript:string;confidence?:number}>,resultIndex=0){this.onresult?.({results:results.map(row=>({isFinal:row.isFinal,0:{transcript:row.transcript,confidence:row.confidence}})),resultIndex});}
}
function targetWith(instance?:FakeRecognition):Window {const w:any={};if(instance)w.SpeechRecognition=function(){return instance;};return w as Window;}

test.describe("Chat 04 speech recognition adapter",()=>{
 test("detects browser support",()=>{expect(speechRecognitionAvailable(targetWith())).toBe(false);expect(speechRecognitionAvailable(targetWith(new FakeRecognition()))).toBe(true);});
 test("keeps interim text separate and accumulates finalized text",()=>{
  const fake=new FakeRecognition(),seen:any[]=[];
  const session=startSpeechRecognition("en-IN",{onTranscript:value=>seen.push(value)},targetWith(fake));
  expect(session).not.toBeNull();expect(session?.active).toBe(true);
  fake.emit([{isFinal:false,transcript:"hello"}]);
  expect(seen[0]).toMatchObject({finalText:"",interimText:"hello",locale:"en-IN",confidence:null});expect(seen[0].captureStartedAt).toBeGreaterThan(0);expect(seen[0].lastResultAt).toBeGreaterThan(0);
  fake.emit([{isFinal:true,transcript:"Hello",confidence:0.91}],0);
  expect(seen[1]).toMatchObject({finalText:"Hello",interimText:"",locale:"en-IN",confidence:0.91});
  // Native result lists retain previous final entries; a later resultIndex
  // must not append the earlier finalized transcript a second time.
  fake.emit([{isFinal:true,transcript:"Hello"},{isFinal:true,transcript:"world"}],1);
  expect(seen[2]).toMatchObject({finalText:"Hello world",interimText:"",locale:"en-IN",confidence:0.91});
  session?.stop();expect(fake.stopped).toBe(true);
 });
 test("retains unchanged interim hypotheses when a later result changes",()=>{const fake=new FakeRecognition(),seen:any[]=[];startSpeechRecognition("en-IN",{onTranscript:value=>seen.push(value)},targetWith(fake));fake.emit([{isFinal:false,transcript:"hello"}],0);fake.emit([{isFinal:false,transcript:"hello"},{isFinal:true,transcript:"world"}],1);expect(seen[1]).toMatchObject({finalText:"world",interimText:"hello",locale:"en-IN"});});
 test("supports continuous capture and reports native speech activity",()=>{const fake=new FakeRecognition(),events:string[]=[];const session=startSpeechRecognition("en-IN",{onSpeechStart:()=>events.push("start"),onSpeechEnd:()=>events.push("end")},targetWith(fake),{continuous:true});expect(fake.continuous).toBe(true);fake.onspeechstart?.();fake.onspeechend?.();expect(events).toEqual(["start","end"]);session?.abort();});
 test("normalizes permission errors and closes the session",()=>{
  const fake=new FakeRecognition(),errors:string[]=[],ended:any[]=[];
  const callbacks:SpeechRecognitionCallbacks={onError:value=>errors.push(value),onEnd:value=>ended.push(value)};
  startSpeechRecognition("hi-IN",callbacks,targetWith(fake));
  fake.onerror?.({error:"not-allowed"});fake.onend?.();
  expect(errors).toEqual(["not-allowed"]);expect(ended[0].error).toBe("not-allowed");expect(ended).toHaveLength(1);
 });
 test("fails closed when recognition is unavailable",()=>{let received: string | undefined; const onError=(value: string)=>{received=value;}; expect(startSpeechRecognition("hi-IN",{onError},targetWith())).toBeNull(); expect(received).toBe("unsupported");});
 test("uses explicit user locale before character default",()=>{expect(resolveSpeechLocale("hi-IN","en-IN")).toBe("hi-IN");expect(resolveSpeechLocale(undefined,"hi-IN")).toBe("hi-IN");expect(resolveSpeechLocale()).toBe("en-IN");});
 test("does not silently relabel an unsupported explicit locale",()=>{expect(resolveSpeechLocale("fr-FR","en-IN")).toBeNull();});
 test("canonicalizes supported locale casing and separators",()=>{expect(resolveSpeechLocale("HI_in","en-IN")).toBe("hi-IN");expect(resolveSpeechLocale(undefined,"en_us")).toBe("en-US");});
 test("classifies Hindi, Latin and Hinglish scripts without changing locale",()=>{expect(classifySpeechText("नमस्ते")).toBe("hindi");expect(classifySpeechText("Hello there")).toBe("latin");expect(classifySpeechText("Hello दोस्त")).toBe("mixed");expect(classifySpeechText("123 !?")).toBe("other");});
 test("preserves code-switched transcript content without transliteration",()=>{const original="  Hello दोस्त, कैसे हो?  ";expect(preserveSpeechTranscript(original)).toBe("Hello दोस्त, कैसे हो?");});

});
