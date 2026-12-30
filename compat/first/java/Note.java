import jakarta.persistence.*;
import java.time.Instant;
import org.hibernate.annotations.CreationTimestamp;

@Entity
@Table(name = "notes_hibernate")
public class Note {
    @Id
    @GeneratedValue
    Long id;
    @Column(unique = true, length = 80)
    String body;
    @CreationTimestamp
    Instant made;
}
