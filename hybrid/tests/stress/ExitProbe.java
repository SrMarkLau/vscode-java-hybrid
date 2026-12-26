import com.sun.jdi.*;
import com.sun.jdi.event.*;
import com.sun.jdi.request.*;
import java.util.concurrent.TimeUnit;

/**
 * Compare Java 7 shutdown with and without an explicit VM death request.
 * Arguments: target JDK home, repetitions, comma-separated combinations of
 * s (thread start), d (thread death), t (stringify), q (late queries), v (death barrier),
 * b (last return after hooks), x (dispose).
 */
public class ExitProbe {
    static BreakpointRequest prepare(EventRequestManager mgr, ReferenceType type) {
        var method=type.methodsByName("sequence","()V").get(0);
        var bp=mgr.createBreakpointRequest(method.locationOfCodeIndex(method.bytecodes().length-1));
        bp.setSuspendPolicy(EventRequest.SUSPEND_ALL);
        bp.enable();
        return bp;
    }
    public static void main(String[] args) throws Exception {
        var connector = Bootstrap.virtualMachineManager().listeningConnectors().stream()
            .filter(c->c.transport().name().equals("dt_socket")).findFirst().get();
        var options=connector.defaultArguments();
        options.get("localAddress").setValue("127.0.0.1");
        options.get("timeout").setValue("7000");
        int failures=0;
        for (int n=0;n<Integer.parseInt(args[1]);n++) for (String mode : args[2].split(",")) {
            String address=connector.startListening(options);
            Process process=new ProcessBuilder(args[0]+"/bin/java.exe","-agentlib:jdwp=transport=dt_socket,suspend=y,server=n,address="+address,"-cp","lab/maven/target/classes","demo.App").start();
            VirtualMachine vm;
            try {
                vm=connector.accept(options);
            } catch (Exception e) {
                process.destroyForcibly();
                throw e;
            } finally {
                connector.stopListening(options);
            }
            boolean death=false,hit=false,afterHooks=false;
            try {
                var mgr=vm.eventRequestManager();
                if(mode.contains("s")) {
                    var req=mgr.createThreadStartRequest();
                    req.setSuspendPolicy(EventRequest.SUSPEND_NONE);
                    req.enable();
                }
                if(mode.contains("d")) {
                    var req=mgr.createThreadDeathRequest();
                    req.setSuspendPolicy(EventRequest.SUSPEND_NONE);
                    req.enable();
                }
                if(mode.contains("v")){
                    var req=mgr.createVMDeathRequest();
                    req.setSuspendPolicy(EventRequest.SUSPEND_ALL);
                    req.enable();
                }
                BreakpointRequest early=null;
                if (mode.contains("b")) {
                    var types=vm.classesByName("java.lang.Shutdown");
                    if (!types.isEmpty()) early=prepare(mgr,types.get(0));
                    else {
                        var shutdown=mgr.createClassPrepareRequest();
                        shutdown.addClassFilter("java.lang.Shutdown");
                        shutdown.enable();
                    }
                }
                var prep=mgr.createClassPrepareRequest();
                prep.addClassFilter("demo.App");
                prep.enable();
                outer: while(true) {
                    EventSet set=vm.eventQueue().remove(7000);
                    if(set==null) throw new IllegalStateException("timeout");
                    for(Event event:set) {
                        if(event instanceof VMDeathEvent) death=true;
                        if(event instanceof VMDisconnectEvent) break outer;
                        if(event instanceof ClassPrepareEvent e) {
                            if (e.referenceType().name().equals("java.lang.Shutdown")) {
                                early=prepare(mgr,e.referenceType());
                                continue;
                            }
                            var bp=mgr.createBreakpointRequest(e.referenceType().locationsOfLine(6).get(0));
                            bp.setSuspendPolicy(EventRequest.SUSPEND_EVENT_THREAD);
                            bp.enable();
                        }
                        if(event instanceof BreakpointEvent e) {
                            if (early!=null && e.request()==early) {
                                afterHooks=true;
                                break;
                            }
                            var frame=e.thread().frame(0);
                            hit=frame.getValue(frame.visibleVariableByName("answer")).toString().equals("42");
                        }
                        if(mode.contains("t")) event.toString();
                    }
                    if((afterHooks || (death && !mode.contains("b"))) && mode.contains("x")) {
                        vm.dispose();
                        break;
                    }
                    set.resume();
                    if(hit && !death && mode.contains("q")) {
                        for (int j=0;j<10;j++) for(var t:vm.allThreads()) {
                            try { t.name(); t.suspendCount(); } catch(ObjectCollectedException ignored) {}
                        }
                    }
                }
            } catch (VMDisconnectedException ignore) {
            } finally {
                if(!process.waitFor(5,TimeUnit.SECONDS)) {
                    process.destroyForcibly();
                    throw new IllegalStateException("Target did not exit: "+mode+" iteration "+n);
                }
            }
            var err=new String(process.getErrorStream().readAllBytes()).trim();
            var out=new String(process.getInputStream().readAllBytes()).trim();
            System.out.printf("%s %d hit=%s death=%s afterHooks=%s exit=%d jdwp=%s result=%s%n",mode,n,hit,death,afterHooks,process.exitValue(),err.contains("JDWP"),out.contains("HYBRID 42"));
            if(!err.isEmpty()) System.err.println(err);
            if(!hit || process.exitValue()!=0 || !out.contains("HYBRID 42 JVM 1.7.") || !err.isEmpty()
                    || (mode.contains("v") && !death) || (mode.contains("b") && !afterHooks)) failures++;
        }
        if(failures>0) throw new AssertionError("Failures: "+failures);
    }
}
