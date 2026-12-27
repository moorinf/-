package cn.spares;

import java.util.Map;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.http.converter.HttpMessageNotReadableException;

@RestController
@RequestMapping("/api")
public class Api {
    private final Inventory service;
    public Api(Inventory service) { this.service = service; }

    @GetMapping("/state")
    Inventory.State state() { return service.read(); }

    @PostMapping(path="/movements", consumes="application/json")
    Inventory.Flow record(@RequestBody Inventory.Command command) { return service.post(command); }

    @ExceptionHandler(Inventory.Problem.class)
    ResponseEntity<?> problem(Inventory.Problem e) {
        return ResponseEntity.status(e.status).body(Map.of("message",e.getMessage()));
    }

    @ExceptionHandler(HttpMessageNotReadableException.class)
    ResponseEntity<?> invalid() {
        return ResponseEntity.badRequest().body(Map.of("message","请求格式错误，请检查数量与编号"));
    }
}
